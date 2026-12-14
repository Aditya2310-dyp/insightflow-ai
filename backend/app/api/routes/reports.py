import logging

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.core.security import get_current_user
from app.core.storage import get_dataset_file_path
from app.database.connection import (
    get_datasets_collection,
    get_visualizations_collection,
    get_conversations_collection,
    get_reports_collection
)
from app.schemas.report import ReportCreateRequest
from app.services.data_reader import read_dataset
from app.services.report_generator import generate_report_content
from app.services.report_insights import write_ai_summary
from app.services.report_exporter import build_excel, build_pdf


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)


def validate_id(value: str):
    if not ObjectId.is_valid(value):
        raise HTTPException(
            status_code=400,
            detail="Invalid ID"
        )


@router.post("")
async def create_report(
    request: ReportCreateRequest,
    current_user=Depends(get_current_user),
    datasets=Depends(get_datasets_collection),
    visualizations=Depends(get_visualizations_collection),
    conversations=Depends(get_conversations_collection),
    reports=Depends(get_reports_collection)
):

    validate_id(request.dataset_id)

    user_id = str(current_user["_id"])

    dataset = await datasets.find_one({
        "_id": ObjectId(request.dataset_id),
        "user_id": user_id
    })

    if not dataset:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    storage_filename = dataset.get("storage_path")

    if not storage_filename:
        raise HTTPException(
            status_code=400,
            detail="Dataset has no uploaded file"
        )

    try:
        dataframe = read_dataset(
            get_dataset_file_path(storage_filename)
        )

        saved_visualizations = []

        if request.include_visualizations:
            saved_visualizations = await visualizations.find({
                "dataset_id": request.dataset_id,
                "user_id": user_id
            }).sort("created_at", -1).to_list(length=100)

            for chart in saved_visualizations:
                chart["id"] = str(chart.pop("_id"))
                chart.pop("user_id", None)

        ai_analysis = []

        if request.include_ai_analysis:
            saved_conversations = await conversations.find({
                "dataset_id": request.dataset_id,
                "user_id": user_id
            }).sort("created_at", -1).to_list(length=100)

            for conversation in saved_conversations:
                ai_analysis.append({
                    "question": conversation.get("question", ""),
                    "messages": conversation.get("messages", [])
                })

        report = generate_report_content(
            dataframe=dataframe,
            dataset=dataset,
            title=request.title,
            include_overview=request.include_overview,
            include_data_quality=request.include_data_quality,
            include_visualizations=request.include_visualizations,
            include_ai_analysis=request.include_ai_analysis,
            saved_visualizations=saved_visualizations,
            ai_analysis=ai_analysis,
            question=request.question.strip()
        )

        if request.include_ai_summary:
            summary = report["sections"]["summary"]
            text = await write_ai_summary(
                dataset["name"],
                [str(column) for column in dataframe.columns],
                [item["text"] for item in summary["insights"]]+
                summary["key_findings"],
                summary["question"]
            )

            if text:
                summary["text"] = text
                summary["ai_written"] = True

        report["user_id"] = user_id

        result = await reports.insert_one(report)

        return {
            "id": str(result.inserted_id),
            "title": report["title"],
            "dataset_id": request.dataset_id,
            "dataset_name": dataset["name"],
            "created_at": report["created_at"],
            "message": "Report generated successfully"
        }

    except FileNotFoundError:
        raise HTTPException(
            status_code=404,
            detail="Dataset file not found"
        )

    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Report generation failed")
        raise HTTPException(
            status_code=500,
            detail="Report generation failed"
        )


@router.get("")
async def get_reports(
    current_user=Depends(get_current_user),
    reports=Depends(get_reports_collection)
):

    user_id = str(current_user["_id"])

    cursor = reports.find({
        "user_id": user_id
    }).sort("created_at", -1)

    documents = await cursor.to_list(length=100)

    return {
        "total": len(documents),
        "reports": [
            {
                "id": str(report["_id"]),
                "title": report["title"],
                "dataset_id": report["dataset_id"],
                "dataset_name": report["dataset_name"],
                "created_at": report["created_at"]
            }
            for report in documents
        ]
    }


@router.get("/{report_id}")
async def get_report(
    report_id: str,
    current_user=Depends(get_current_user),
    reports=Depends(get_reports_collection)
):

    validate_id(report_id)

    report = await reports.find_one({
        "_id": ObjectId(report_id),
        "user_id": str(current_user["_id"])
    })

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Report not found"
        )

    report["id"] = str(report.pop("_id"))
    report.pop("user_id", None)

    return report


@router.delete("/{report_id}")
async def delete_report(
    report_id: str,
    current_user=Depends(get_current_user),
    reports=Depends(get_reports_collection)
):

    validate_id(report_id)

    result = await reports.delete_one({
        "_id": ObjectId(report_id),
        "user_id": str(current_user["_id"])
    })

    if result.deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail="Report not found"
        )

    return {
        "message": "Report deleted successfully",
        "id": report_id
    }


@router.get("/{report_id}/export/pdf")
async def export_report_pdf(
    report_id: str,
    current_user=Depends(get_current_user),
    reports=Depends(get_reports_collection)
):

    validate_id(report_id)

    report = await reports.find_one({
        "_id": ObjectId(report_id),
        "user_id": str(current_user["_id"])
    })

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Report not found"
        )

    return StreamingResponse(
        build_pdf(report),
        media_type="application/pdf",
        headers={
            "Content-Disposition":
                f'attachment; filename="report_{report_id}.pdf"'
        }
    )


@router.get("/{report_id}/export/xlsx")
async def export_report_excel(
    report_id: str,
    current_user=Depends(get_current_user),
    reports=Depends(get_reports_collection)
):

    validate_id(report_id)

    report = await reports.find_one({
        "_id": ObjectId(report_id),
        "user_id": str(current_user["_id"])
    })

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Report not found"
        )

    return StreamingResponse(
        build_excel(report),
        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition":
                f'attachment; filename="report_{report_id}.xlsx"'
        }
    )
