from pathlib import Path
import pandas as pd

SUPPORTED_EXTENSIONS = {".csv",".xlsx"}

def read_dataset(file_path: str | Path) ->pd.DataFrame:
    """
    Read an uploaded CSV or Excel file and return a Pandas DataFrame 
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
        # 3. Read CSV files
        if extension == ".csv":
            dataframe = pd.read_csv(file_path)

        # 4. Read Excel files
        else:
            dataframe = pd.read_excel(
                file_path,
                engine="openpyxl"
            )

        # 5. Return the DataFrame
        return dataframe

    except pd.errors.EmptyDataError:
        raise ValueError("The uploaded file is empty")

    except pd.errors.ParserError:
        raise ValueError("Unable to parse the CSV file")

    except UnicodeDecodeError:
        raise ValueError("The CSV file has an unsupported text encoding")

    except Exception as error:
        raise ValueError(
            f"Unable to read dataset: {str(error)}"
        ) from error