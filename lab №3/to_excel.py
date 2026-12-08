import sys
import pandas as pd
from openpyxl.chart import LineChart, Reference
from openpyxl.utils import get_column_letter

def format_procs_label(n):
    if n == 1:
        return "1 процесс"
    elif 2 <= n <= 4:
        return f"{n} процесса"
    return f"{n} процессов"

def build_line_chart(ws, title, y_title, x_title, min_col, min_row, max_col, max_row, style=10):
    chart = LineChart()
    chart.title = title
    chart.style = style
    chart.y_axis.title = y_title
    chart.x_axis.title = x_title
    chart.width = 18
    chart.height = 11

    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.x_axis.tickLblPos = "low"
    chart.y_axis.tickLblPos = "nextTo"

    data = Reference(ws, min_col=min_col, min_row=min_row, max_col=max_col, max_row=max_row)
    cats = Reference(ws, min_col=1, min_row=min_row + 1, max_row=max_row)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)

    markers = ['circle', 'square', 'diamond', 'triangle', 'x', 'star']
    for idx, series in enumerate(chart.series):
        series.marker.symbol = markers[idx % len(markers)]
        series.marker.size = 7
        series.graphicalProperties.line.width = 25000 

    return chart

def convert_mpi_to_excel(csv_file, xlsx_file):
    try:
        df = pd.read_csv(csv_file, sep=';')
        
        df = df.groupby(['Processes', 'Size_N'], as_index=False).agg({
            'Time_ms': 'mean',
            'Memory_MB': 'first',
            'Verified': 'last'
        })

        t1_map = df[df['Processes'] == 1].set_index('Size_N')['Time_ms'].to_dict()
        
        if not t1_map:
            print("[WARNING] В файле нет замеров для 1 процесса (Processes == 1)! Speedup не будет рассчитан.")
            df['Speedup'] = 0.0
            df['Efficiency'] = 0.0
        else:
            df['Speedup'] = df.apply(lambda row: t1_map.get(row['Size_N'], 0) / row['Time_ms'], axis=1)
            df['Efficiency'] = df['Speedup'] / df['Processes']

        for col in ['Time_ms', 'Speedup', 'Efficiency', 'Memory_MB']:
            if col in df.columns:
                df[col] = df[col].round(3)

        pivot_time = df.pivot(index='Size_N', columns='Processes', values='Time_ms')
        pivot_time.columns = [format_procs_label(c) for c in pivot_time.columns]

        pivot_speedup = df.pivot(index='Size_N', columns='Processes', values='Speedup')
        pivot_speedup.columns = [format_procs_label(c) for c in pivot_speedup.columns]

        pivot_eff = df.pivot(index='Size_N', columns='Processes', values='Efficiency')
        pivot_eff.columns = [format_procs_label(c) for c in pivot_eff.columns]

        with pd.ExcelWriter(xlsx_file, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Все замеры MPI', index=False)
            
            sheet_charts = 'Графики MPI'
            
            r_time = 1
            pivot_time.to_excel(writer, sheet_name=sheet_charts, startrow=r_time, startcol=0)
            
            r_speedup = r_time + len(pivot_time) + 5
            pivot_speedup.to_excel(writer, sheet_name=sheet_charts, startrow=r_speedup, startcol=0)

            r_eff = r_speedup + len(pivot_speedup) + 5
            pivot_eff.to_excel(writer, sheet_name=sheet_charts, startrow=r_eff, startcol=0)

            ws = writer.sheets[sheet_charts]
            ws[f'A{r_time}'] = "Время выполнения (мс)"
            ws[f'A{r_speedup}'] = "Ускорение (Speedup = T1 / Tp)"
            ws[f'A{r_eff}'] = "Эффективность (Efficiency = Speedup / p)"


            chart_time = build_line_chart(
                ws, "Время выполнения MPI (мс)", "Время (мс)", "Размер матрицы N",
                2, r_time + 1, 1 + len(pivot_time.columns), r_time + 1 + len(pivot_time), style=10
            )
            ws.add_chart(chart_time, "H2")

            chart_speedup = build_line_chart(
                ws, "Ускорение (Speedup) от размера задачи", "Ускорение (раз)", "Размер матрицы N",
                2, r_speedup + 1, 1 + len(pivot_speedup.columns), r_speedup + 1 + len(pivot_speedup), style=12
            )
            ws.add_chart(chart_speedup, "H24")

            chart_eff = build_line_chart(
                ws, "Эффективность распараллеливания MPI", "Эффективность (доли)", "Размер матрицы N",
                2, r_eff + 1, 1 + len(pivot_eff.columns), r_eff + 1 + len(pivot_eff), style=11
            )
            ws.add_chart(chart_eff, "H46")

            for name in writer.sheets:
                sheet = writer.sheets[name]
                for idx, col in enumerate(sheet.columns, 1):
                    col_letter = get_column_letter(idx)
                    max_len = max((len(str(cell.value or '')) for cell in col), default=0)
                    sheet.column_dimensions[col_letter].width = max_len + 4

        print(f"[OK] Отчет Excel успешно создан: {xlsx_file}")
    except Exception as e:
        print(f"[ERROR] Ошибка при создании Excel: {e}")

if __name__ == "__main__":
    csv_path = sys.argv[1] if len(sys.argv) > 1 else "mpi_korolev_report.csv"
    xlsx_path = sys.argv[2] if len(sys.argv) > 2 else "mpi_korolev_report.xlsx"
    convert_mpi_to_excel(csv_path, xlsx_path)




