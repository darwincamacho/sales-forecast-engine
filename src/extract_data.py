from datetime import date

from src.database import test_connection
from src.extractor import extract_bitel_history


def main() -> None:
    test_connection()

    dataframe = extract_bitel_history(
        start_date=date(2026, 1, 1),
        end_date=date.today(),
    )

    print("\nResumen de extracción")
    print(f"Filas: {len(dataframe):,}")
    print(f"Columnas: {len(dataframe.columns)}")
    print(f"Fecha mínima: {dataframe['FECHA'].min()}")
    print(f"Fecha máxima: {dataframe['FECHA'].max()}")

    print("\nTipos de datos")
    print(dataframe.dtypes)

    print("\nPrimeros registros")
    print(dataframe.head())


if __name__ == "__main__":
    main()