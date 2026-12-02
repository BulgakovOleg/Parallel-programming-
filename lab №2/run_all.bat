@echo off
chcp 65001 > nul
setlocal enabledelayedexpansion

set EXE_NAME=lab2.exe
set CSV_OUT=full_report.csv
set XLSX_OUT=full_report.xlsx
set PYTHON_EXE="C:\Users\Pro\AppData\Local\Programs\Python\Python313\python.exe"

echo Обнаружено логических ядер в системе: %NUMBER_OF_PROCESSORS%
del %CSV_OUT% 2> nul

if %NUMBER_OF_PROCESSORS% GEQ 1 (
    echo.
    echo === ЭКСПЕРИМЕНТ 1: Работа на 1 ядре ===
    for %%N in (200 400 800 1200 1600 2000) do (
        start /affinity 1 /b /wait %EXE_NAME% %%N 1 %CSV_OUT%
    )
)

if %NUMBER_OF_PROCESSORS% GEQ 2 (
    echo.
    echo === ЭКСПЕРИМЕНТ 2: Работа на 2 ядрах ===
    for %%N in (200 400 800 1200 1600 2000) do (
        start /affinity 3 /b /wait %EXE_NAME% %%N 2 %CSV_OUT%
    )
)

if %NUMBER_OF_PROCESSORS% GEQ 4 (
    echo.
    echo === ЭКСПЕРИМЕНТ 3: Работа на 4 ядрах ===
    for %%N in (200 400 800 1200 1600 2000) do (
        start /affinity F /b /wait %EXE_NAME% %%N 4 %CSV_OUT%
    )
)

if %NUMBER_OF_PROCESSORS% GEQ 8 (
    echo.
    echo === ЭКСПЕРИМЕНТ 4: Работа на 8 ядрах ===
    for %%N in (200 400 800 1200 1600 2000) do (
        start /affinity FF /b /wait %EXE_NAME% %%N 8 %CSV_OUT%
    )
)

if %NUMBER_OF_PROCESSORS% GEQ 12 (
    echo.
    echo === ЭКСПЕРИМЕНТ 5: Работа на 12 ядрах ===
    for %%N in (200 400 800 1200 1600 2000) do (
        start /affinity FFFF /b /wait %EXE_NAME% %%N 12 %CSV_OUT%
    )
)

if %NUMBER_OF_PROCESSORS% GEQ 16 (
    echo.
    echo === ЭКСПЕРИМЕНТ 6: Работа на 16 ядрах ===
    for %%N in (200 400 800 1200 1600 2000) do (
        start /affinity FFFF /b /wait %EXE_NAME% %%N 16 %CSV_OUT%
    )
)

echo.
echo === КОНВЕРТАЦИЯ В EXCEL И ПОСТРОЕНИЕ ГРАФИКОВ ===
%PYTHON_EXE% to_excel.py %CSV_OUT% %XLSX_OUT%

echo.
echo Готово! Откройте файл %XLSX_OUT% для просмотра результатов и графиков.
pause
