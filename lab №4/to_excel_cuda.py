import sys
import pandas as pd
from openpyxl.chart import LineChart, Reference
from openpyxl.utils import get_column_letter

def convert_cuda_to_excel(csv_file, xlsx_file):
    try:
        df = pd.read_csv(csv_file, sep=';')
        
        for col in ['Kernel_Time_ms', 'Total_Time_ms', 'CPU_Time_ms', 'Speedup_Kernel', 'Memory_MB']:
            if col in df.columns:
                df[col] = df[col].round(3)

        pivot_kernel = df.pivot(index='Size_N', columns='Block_Config', values='Kernel_Time_ms')
        pivot_speedup = df.pivot(index='Size_N', columns='Block_Config', values='Speedup_Kernel')

        ordered_cols = [c for c in ['8x8', '16x16', '32x32'] if c in pivot_kernel.columns]
        if ordered_cols:
            pivot_kernel = pivot_kernel[ordered_cols]
            pivot_speedup = pivot_speedup[ordered_cols]

        with pd.ExcelWriter(xlsx_file, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Все замеры CUDA', index=False)
            
            sheet_charts = 'Графики и сводная'
            pivot_kernel.to_excel(writer, sheet_name=sheet_charts, startrow=1, startcol=0)
            
            speedup_start_row = len(pivot_kernel) + 5
            pivot_speedup.to_excel(writer, sheet_name=sheet_charts, startrow=speedup_start_row, startcol=0)

            ws = writer.sheets[sheet_charts]
            ws['A1'] = "Чистое время работы ядра GPU (Kernel_Time_ms)"
            ws[f'A{speedup_start_row}'] = "Ускорение относительно CPU (Speedup_Kernel)"

            chart_time = LineChart()
            chart_time.title = "Время вычислений на GPU (мс)"
            chart_time.style = 10
            chart_time.y_axis.title = "Время (мс)"
            chart_time.x_axis.title = "Размер матрицы N"
            chart_time.width = 16
            chart_time.height = 10

            data_time = Reference(ws, min_col=2, min_row=2, max_col=1 + len(pivot_kernel.columns), max_row=2 + len(pivot_kernel))
            cats_time = Reference(ws, min_col=1, min_row=3, max_row=2 + len(pivot_kernel))
            chart_time.add_data(data_time, titles_from_data=True)
            chart_time.set_categories(cats_time)
            ws.add_chart(chart_time, "G2")

            chart_speedup = LineChart()
            chart_speedup.title = "Ускорение GPU относительно CPU (раз)"
            chart_speedup.style = 12
            chart_speedup.y_axis.title = "Ускорение (раз)"
            chart_speedup.x_axis.title = "Размер матрицы N"
            chart_speedup.width = 16
            chart_speedup.height = 10

            data_sp = Reference(ws, min_col=2, min_row=speedup_start_row + 1, max_col=1 + len(pivot_speedup.columns), max_row=speedup_start_row + 1 + len(pivot_speedup))
            cats_sp = Reference(ws, min_col=1, min_row=speedup_start_row + 2, max_row=speedup_start_row + 1 + len(pivot_speedup))
            chart_speedup.add_data(data_sp, titles_from_data=True)
            chart_speedup.set_categories(cats_sp)
            ws.add_chart(chart_speedup, "G22")

            for name in writer.sheets:
                sheet = writer.sheets[name]
                for idx, col in enumerate(sheet.columns, 1):
                    col_letter = get_column_letter(idx)
                    max_len = max((len(str(cell.value or '')) for cell in col), default=0)
                    sheet.column_dimensions[col_letter].width = max_len + 4

        print(f"[OK] Отчет Excel для CUDA успешно создан: {xlsx_file}")
    except Exception as e:
        print(f"[ERROR] Ошибка при создании Excel: {e}")

if __name__ == "__main__":
    csv_path = sys.argv[1] if len(sys.argv) > 1 else "cuda_report.csv"
    xlsx_path = sys.argv[2] if len(sys.argv) > 2 else "cuda_report.xlsx"
    convert_cuda_to_excel(csv_path, xlsx_path)
