from pathlib import Path
import pandas as pd

SUPPORTED_EXTENSIONS = {".csv",".xlsx"}


def read_dataset(file_path: str | Path) -> pd.DataFrame:
    """
    Read an uploaded CSV or Excel file and return a Pandas DataFrame.
    Automatically handles common CSV text encodings.
    """

    file_path = Path(file_path)

    if not file_path.exists() or not file_path.is_file():
        raise FileNotFoundError("Dataset file not found")

    extension = file_path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            "Unsupported file format. Only CSV and XLSX are supported."
        )

    try:
        if extension == ".csv":

            # Detect Unicode byte-order marks (BOM).
            with open(file_path, "rb") as file:
                bom = file.read(4)

            if bom.startswith(b"\xff\xfe\x00\x00") or bom.startswith(b"\x00\x00\xfe\xff"):
                encodings = ["utf-32", "utf-8-sig", "utf-8", "cp1252", "latin1"]
            elif bom.startswith(b"\xff\xfe") or bom.startswith(b"\xfe\xff"):
                encodings = ["utf-16", "utf-8-sig", "utf-8", "cp1252", "latin1"]
            else:
                encodings = [
                    "utf-8-sig",
                    "utf-8",
                    "cp1252",
                    "latin1",
                ]

            last_error = None

            for encoding in encodings:
                try:
                    dataframe = pd.read_csv(
                        file_path,
                        encoding=encoding
                    )
                    return dataframe

                except UnicodeDecodeError as error:
                    last_error = error
                    continue

            raise ValueError(
                "Unable to decode the CSV file. Please check its encoding."
            ) from last_error

        else:
            dataframe = pd.read_excel(
                file_path,
                engine="openpyxl"
            )

        return dataframe

    except pd.errors.EmptyDataError:
        raise ValueError("The uploaded file is empty")

    except pd.errors.ParserError:
        raise ValueError("Unable to parse the CSV file")

    except Exception as error:
        raise ValueError(
            f"Unable to read dataset: {str(error)}"
        ) from error
