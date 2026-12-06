import sys
import pandas as pd
from openpyxl.chart import LineChart, Reference
from openpyxl.chart.axis import ChartLines
from openpyxl.chart.layout import Layout, ManualLayout
from openpyxl.utils import get_column_letter

def build_line_chart(ws, title, y_title, x_title, min_col, min_row, max_col, max_row, style=10):
    chart = LineChart()
    chart.title = title
    chart.style = style
    chart.y_axis.title = y_title
    chart.x_axis.title = x_title
    chart.width = 19
    chart.height = 12

    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.y_axis.scaling.min = 0
    chart.x_axis.crosses = "min"
    chart.y_axis.majorGridlines = ChartLines()

    chart.layout = Layout(
        manualLayout=ManualLayout(
            x=0.12, y=0.12,
            h=0.72, w=0.72,
            xMode="edge", yMode="edge"
        )
    )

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

def convert_cuda_to_excel(csv_file, xlsx_file):
    try:
        df = pd.read_csv(csv_file, sep=None, engine='python')
        
        for col in ['Kernel_Time_ms', 'Total_Time_ms', 'CPU_Time_ms', 'Speedup_Kernel', 'Memory_MB']:
            if col in df.columns:
                df[col] = df[col].round(3)

        pivot_kernel = df.pivot(index='Size_N', columns='Block_Config', values='Kernel_Time_ms')
        pivot_speedup = df.pivot(index='Size_N', columns='Block_Config', values='Speedup_Kernel')

        ordered_cols = [c for c in ['8x8', '16x16', '32x32'] if c in pivot_kernel.columns]
        if ordered_cols:
            pivot_kernel = pivot_kernel[ordered_cols]
            pivot_speedup = pivot_speedup[ordered_cols]

        target_block = '16x16' if '16x16' in df['Block_Config'].values else df['Block_Config'].iloc[0]
        df_pcie = df[df['Block_Config'] == target_block].set_index('Size_N')[['Kernel_Time_ms', 'Total_Time_ms']]
        df_pcie.columns = ['Чистое ядро (Kernel)', 'С копированием PCIe (Total)']

        with pd.ExcelWriter(xlsx_file, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Все замеры CUDA', index=False)
            
            sheet_charts = 'Графики и сводная'
            
            r1 = 1
            pivot_kernel.to_excel(writer, sheet_name=sheet_charts, startrow=r1, startcol=0)
            
            r2 = r1 + len(pivot_kernel) + 5
            pivot_speedup.to_excel(writer, sheet_name=sheet_charts, startrow=r2, startcol=0)

            r3 = r2 + len(pivot_speedup) + 5
            df_pcie.to_excel(writer, sheet_name=sheet_charts, startrow=r3, startcol=0)

            ws = writer.sheets[sheet_charts]
            ws[f'A{r1}'] = "Чистое время работы ядра GPU (Kernel_Time_ms)"
            ws[f'A{r2}'] = "Ускорение относительно CPU (Speedup_Kernel)"
            ws[f'A{r3}'] = f"Влияние копирования памяти PCIe (блок {target_block}, мс)"

            chart_time = build_line_chart(
                ws, "Чистое время вычислений ядра GPU (мс)", "Время (мс)", "Размер матрицы N",
                2, r1 + 1, 1 + len(pivot_kernel.columns), r1 + 1 + len(pivot_kernel), style=10
            )
            ws.add_chart(chart_time, "G2")

            chart_speedup = build_line_chart(
                ws, "Ускорение ядра GPU относительно CPU (раз)", "Ускорение (раз)", "Размер матрицы N",
                2, r2 + 1, 1 + len(pivot_speedup.columns), r2 + 1 + len(pivot_speedup), style=12
            )
            ws.add_chart(chart_speedup, "G26")

            chart_pcie = build_line_chart(
                ws, f"Накладные расходы PCIe: Kernel vs Total ({target_block})", "Время (мс)", "Размер матрицы N",
                2, r3 + 1, 1 + len(df_pcie.columns), r3 + 1 + len(df_pcie), style=11
            )
            ws.add_chart(chart_pcie, "G50")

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

