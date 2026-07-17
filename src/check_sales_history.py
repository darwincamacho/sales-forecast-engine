from datetime import date

from src.extractor import extract_bitel_sales_history


def main():

    df = extract_bitel_sales_history(
        start_date=date(2026, 4, 1),
        end_date=date.today()
    )

    print("\n===== HISTÓRICO DE VENTAS BITEL =====\n")

    print(f"Total de registros : {len(df):,}")
    print(f"Fecha mínima       : {df['FECHA'].min()}")
    print(f"Fecha máxima       : {df['FECHA'].max()}")

    print("\nVentas por FECMES")

    print(
        df.groupby("FECMES")
          .agg(
              Ventas=("Q_VENTA", "sum"),
              Clientes=("DNI_CLIENTE", "nunique"),
              Asesores=("CODIGO_USUARIO", "nunique")
          )
    )

    # <<< AGREGA EL CÓDIGO AQUÍ >>>
    print("\nVentas por tipo de venta")

    print(
        df.groupby("tipo_venta")
        .agg(
            Ventas=("Q_VENTA", "sum"),
            Clientes=("DNI_CLIENTE", "nunique"),
            Asesores=("CODIGO_USUARIO", "nunique"),
        )
        .sort_values("Ventas", ascending=False)
    )

    ventas_diarias = (
        df.groupby("FECHA", as_index=False)
        .agg(
            Ventas=("Q_VENTA", "sum"),
            Clientes=("DNI_CLIENTE", "nunique"),
            Asesores=("CODIGO_USUARIO", "nunique"),
        )
        .sort_values("FECHA")
    )

    ventas_diarias["DIA_SEMANA"] = (
        ventas_diarias["FECHA"]
        .dt.day_name()
    )

    print("\nVentas diarias")
    print(ventas_diarias.to_string(index=False))


if __name__ == "__main__":
    main()
    