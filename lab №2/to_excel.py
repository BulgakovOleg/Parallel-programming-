import sys
import pandas as pd
from openpyxl.chart import LineChart, Reference
from openpyxl.utils import get_column_letter

def convert_to_excel_with_charts(csv_file, xlsx_file):
    try:
        df = pd.read_csv(csv_file, sep=';')
        
        for col in ['Time_ms', 'Speedup', 'Efficiency', 'Memory_MB']:
            if col in df.columns:
                df[col] = df[col].round(3)

        max_cores = df['Active_Cores'].max() if 'Active_Cores' in df.columns else 1
        df_max_cores = df[df['Active_Cores'] == max_cores] if 'Active_Cores' in df.columns else df

        pivot_time = df_max_cores.pivot(index='Size_N', columns='Threads', values='Time_ms')
        pivot_speedup = df_max_cores.pivot(index='Size_N', columns='Threads', values='Speedup')

        with pd.ExcelWriter(xlsx_file, engine='openpyxl') as writer:
            # Лист 1: Все сырые замеры
            df.to_excel(writer, sheet_name='Все замеры', index=False)
            
            sheet_charts = 'Графики и сводная'
            pivot_time.to_excel(writer, sheet_name=sheet_charts, startrow=1, startcol=0)
            
            speedup_start_row = len(pivot_time) + 5
            pivot_speedup.to_excel(writer, sheet_name=sheet_charts, startrow=speedup_start_row, startcol=0)

            ws = writer.sheets[sheet_charts]
            ws['A1'] = f"Время выполнения (мс) при {max_cores} активных ядрах"
            ws[f'A{speedup_start_row}'] = f"Ускорение (Speedup) при {max_cores} активных ядрах"

            chart_time = LineChart()
            chart_time.title = "Время выполнения (мс)"
            chart_time.style = 10
            chart_time.y_axis.title = "Время (мс)"
            chart_time.x_axis.title = "Размер матрицы N"
            chart_time.width = 16
            chart_time.height = 10

            data_time = Reference(ws, min_col=2, min_row=2, max_col=1 + len(pivot_time.columns), max_row=2 + len(pivot_time))
            cats_time = Reference(ws, min_col=1, min_row=3, max_row=2 + len(pivot_time))
            chart_time.add_data(data_time, titles_from_data=True)
            chart_time.set_categories(cats_time)
            ws.add_chart(chart_time, "H2")

            chart_speedup = LineChart()
            chart_speedup.title = "Ускорение (S = T1 / Tp)"
            chart_speedup.style = 12
            chart_speedup.y_axis.title = "Ускорение (раз)"
            chart_speedup.x_axis.title = "Размер матрицы N"
            chart_speedup.width = 16
            chart_speedup.height = 10

            data_sp = Reference(ws, min_col=2, min_row=speedup_start_row + 1, max_col=1 + len(pivot_speedup.columns), max_row=speedup_start_row + 1 + len(pivot_speedup))
            cats_sp = Reference(ws, min_col=1, min_row=speedup_start_row + 2, max_row=speedup_start_row + 1 + len(pivot_speedup))
            chart_speedup.add_data(data_sp, titles_from_data=True)
            chart_speedup.set_categories(cats_sp)
            ws.add_chart(chart_speedup, "H22")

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


