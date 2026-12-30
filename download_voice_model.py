from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile


MODEL_NAME = "vosk-model-small-en-us-0.15"
MODEL_URL = f"https://alphacephei.com/vosk/models/{MODEL_NAME}.zip"
MODEL_DIRECTORY = Path(__file__).resolve().parent / "models" / MODEL_NAME


def main():
    if MODEL_DIRECTORY.is_dir():
        print("Offline English voice model is already installed.")
        return

    MODEL_DIRECTORY.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="marvin-vosk-") as temporary_directory:
        temporary_path = Path(temporary_directory)
        archive_path = temporary_path / f"{MODEL_NAME}.zip"
        with urlopen(MODEL_URL, timeout=60) as response:
            with archive_path.open("wb") as archive_file:
                copyfileobj(response, archive_file)

        with ZipFile(archive_path) as archive:
            for member in archive.infolist():
                extracted_path = (temporary_path / member.filename).resolve()
                if not extracted_path.is_relative_to(temporary_path.resolve()):
                    raise ValueError("The downloaded model archive has an unsafe path.")
            archive.extractall(temporary_path)

        extracted_model = temporary_path / MODEL_NAME
        if not (extracted_model / "am").is_dir():
            raise ValueError("The downloaded archive did not contain a Vosk model.")
        extracted_model.replace(MODEL_DIRECTORY)

    print(f"Offline English voice model installed at {MODEL_DIRECTORY}")


if __name__ == "__main__":
    main()
