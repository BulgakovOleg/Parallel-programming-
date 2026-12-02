import sys
import pandas as pd
from openpyxl.chart import LineChart, Reference
from openpyxl.utils import get_column_letter

def format_threads_label(n):
    if n == 1:
        return "1 поток"
    elif 2 <= n <= 4:
        return f"{n} потока"
    return f"{n} потоков"

def format_cores_label(n):
    if n == 1:
        return "1 ядро"
    elif 2 <= n <= 4:
        return f"{n} ядра"
    return f"{n} ядер"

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

def convert_to_excel_with_charts(csv_file, xlsx_file):
    try:
        df = pd.read_csv(csv_file, sep=None, engine='python')
        
        for col in ['Time_ms', 'Speedup', 'Efficiency', 'Memory_MB']:
            if col in df.columns:
                df[col] = df[col].round(3)

        max_cores = df['Active_Cores'].max() if 'Active_Cores' in df.columns else 1
        df_max_cores = df[df['Active_Cores'] == max_cores] if 'Active_Cores' in df.columns else df

        pivot_time = df_max_cores.pivot(index='Size_N', columns='Threads', values='Time_ms')
        pivot_time.columns = [format_threads_label(c) for c in pivot_time.columns]

        pivot_speedup = df_max_cores.pivot(index='Size_N', columns='Threads', values='Speedup')
        pivot_speedup.columns = [format_threads_label(c) for c in pivot_speedup.columns]

        with pd.ExcelWriter(xlsx_file, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Все замеры', index=False)
            
            sheet_charts = 'Графики (потоки)'
            pivot_time.to_excel(writer, sheet_name=sheet_charts, startrow=1, startcol=0)
            
            speedup_start_row = len(pivot_time) + 5
            pivot_speedup.to_excel(writer, sheet_name=sheet_charts, startrow=speedup_start_row, startcol=0)

            ws = writer.sheets[sheet_charts]
            ws['A1'] = f"Время выполнения (мс) при {max_cores} активных ядрах"
            ws[f'A{speedup_start_row}'] = f"Ускорение (Speedup) при {max_cores} активных ядрах"

            chart_time = build_line_chart(
                ws, f"Время выполнения (мс) — {format_cores_label(max_cores)}", "Время (мс)", "Размер матрицы N",
                2, 2, 1 + len(pivot_time.columns), 2 + len(pivot_time), style=10
            )
            ws.add_chart(chart_time, "H2")

            chart_speedup = build_line_chart(
                ws, f"Ускорение (S = T1 / Tp) — {format_cores_label(max_cores)}", "Ускорение (раз)", "Размер матрицы N",
                2, speedup_start_row + 1, 1 + len(pivot_speedup.columns), speedup_start_row + 1 + len(pivot_speedup), style=12
            )
            ws.add_chart(chart_speedup, "H24")

            if 'Active_Cores' in df.columns and df['Active_Cores'].nunique() > 1:
                sheet_cores = 'Сравнение по ядрам'
                max_threads = df['Threads'].max()
                max_n = df['Size_N'].max()

                df_max_th = df[df['Threads'] == max_threads]
                pivot_cores_time = df_max_th.pivot(index='Size_N', columns='Active_Cores', values='Time_ms')
                pivot_cores_time.columns = [format_cores_label(c) for c in pivot_cores_time.columns]

                pivot_cores_sp = df_max_th.pivot(index='Size_N', columns='Active_Cores', values='Speedup')
                pivot_cores_sp.columns = [format_cores_label(c) for c in pivot_cores_sp.columns]

                df_max_n = df[df['Size_N'] == max_n]
                pivot_n_cores = df_max_n.pivot(index='Threads', columns='Active_Cores', values='Time_ms')
                pivot_n_cores.columns = [format_cores_label(c) for c in pivot_n_cores.columns]
                pivot_n_cores.index = [format_threads_label(i) for i in pivot_n_cores.index]

                r1 = 1
                pivot_cores_time.to_excel(writer, sheet_name=sheet_cores, startrow=r1, startcol=0)
                
                r2 = r1 + len(pivot_cores_time) + 5
                pivot_cores_sp.to_excel(writer, sheet_name=sheet_cores, startrow=r2, startcol=0)

                r3 = r2 + len(pivot_cores_sp) + 5
                pivot_n_cores.to_excel(writer, sheet_name=sheet_cores, startrow=r3, startcol=0)

                ws_c = writer.sheets[sheet_cores]
                ws_c[f'A{r1}'] = f"Время выполнения (мс) на {max_threads} потоках при разном числе ядер"
                ws_c[f'A{r2}'] = f"Ускорение (Speedup) на {max_threads} потоках при разном числе ядер"
                ws_c[f'A{r3}'] = f"Масштабируемость на матрице N={max_n} (Время в мс: Потоки vs Ядра)"

                c1 = build_line_chart(
                    ws_c, f"Время (мс) на {max_threads} потоках по ядрам", "Время (мс)", "Размер матрицы N",
                    2, r1 + 1, 1 + len(pivot_cores_time.columns), r1 + 1 + len(pivot_cores_time), style=10
                )
                ws_c.add_chart(c1, "I2")

                c2 = build_line_chart(
                    ws_c, f"Ускорение (Speedup) на {max_threads} потоках по ядрам", "Ускорение (раз)", "Размер матрицы N",
                    2, r2 + 1, 1 + len(pivot_cores_sp.columns), r2 + 1 + len(pivot_cores_sp), style=12
                )
                ws_c.add_chart(c2, "I24")

                c3 = build_line_chart(
                    ws_c, f"Влияние числа ядер и потоков при N={max_n}", "Время (мс)", "Количество потоков",
                    2, r3 + 1, 1 + len(pivot_n_cores.columns), r3 + 1 + len(pivot_n_cores), style=11
                )
                ws_c.add_chart(c3, "I46")

            for name in writer.sheets:
                sheet = writer.sheets[name]
                for idx, col in enumerate(sheet.columns, 1):
                    col_letter = get_column_letter(idx)
                    max_len = max((len(str(cell.value or '')) for cell in col), default=0)
                    sheet.column_dimensions[col_letter].width = max_len + 4

        print(f"[OK] Отчет Excel с графиками успешно создан: {xlsx_file}")
    except Exception as e:
        print(f"[ERROR] Ошибка при создании Excel: {e}")

if __name__ == "__main__":
    csv_path = sys.argv[1] if len(sys.argv) > 1 else "full_report.csv"
    xlsx_path = sys.argv[2] if len(sys.argv) > 2 else "full_report.xlsx"
    convert_to_excel_with_charts(csv_path, xlsx_path)


