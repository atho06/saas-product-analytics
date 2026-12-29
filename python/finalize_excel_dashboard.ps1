# finalize_excel_dashboard.ps1
# Opens excel/saas_product_dashboard.xlsx in Microsoft Excel COM to:
#   1. Add native PivotTables + Slicers sheet (Interactive_Pivot) backed by tblUsers
#   2. Polish chart layout (no overlapping titles/legends, crisp bounds, clean spacing)
#   3. Force full formula recalculation & audit every sheet for Excel errors
#   4. Save workbook & export reports/dashboard.png via PDF -> pypdfium2

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$xlsxPath = Join-Path $projectRoot "excel\saas_product_dashboard.xlsx"
$pdfPath  = Join-Path $projectRoot "reports\_dashboard_tmp.pdf"
$pngPath  = Join-Path $projectRoot "reports\dashboard.png"
New-Item -ItemType Directory -Force -Path (Split-Path $pngPath) | Out-Null

$excel = $null
$wb = $null
try {
    $excel = New-Object -ComObject Excel.Application
    $excel.Visible = $false
    $excel.DisplayAlerts = $false
    $excel.ScreenUpdating = $false

    $wb = $excel.Workbooks.Open($xlsxPath)
    $excel.CalculateFullRebuild()

    # 1. Build Interactive_Pivot sheet with 2 real PivotTables + 2 Slicers
    foreach ($s in @($wb.Sheets)) { if ($s.Name -eq "Interactive_Pivot") { $s.Delete() } }
    $wsPiv = $wb.Sheets.Add([System.Reflection.Missing]::Value, $wb.Sheets.Item("Segments"))
    $wsPiv.Name = "Interactive_Pivot"
    $wsPiv.Cells.Item(1,1).Value2 = "Interactive User Segment Pivot Tables (Source: tblUsers, n = 6,142 Engaged Users)"
    $wsPiv.Cells.Item(1,1).Font.Bold = $true
    $wsPiv.Cells.Item(1,1).Font.Size = 14
    $wsPiv.Cells.Item(2,1).Value2 = "Use the slicers on the right to filter both PivotTables dynamically by User Type or Company Size."
    $wsPiv.Cells.Item(2,1).Font.Italic = $true

    $pc = $wb.PivotCaches().Create(1, "tblUsers")
    $pt = $pc.CreatePivotTable($wsPiv.Range("A4"), "ptUserSegments")
    $pt.PivotFields("primary_device").Orientation = 1
    $pt.PivotFields("activity_status").Orientation = 2
    $df1 = $pt.AddDataField($pt.PivotFields("user_id"), "Users", -4112)
    $df1.NumberFormat = "#,##0"

    $pt2 = $pc.CreatePivotTable($wsPiv.Range("A12"), "ptUserTypeEvents")
    $pt2.PivotFields("user_type_label").Orientation = 1
    $df2 = $pt2.AddDataField($pt2.PivotFields("user_id"), "Engaged Users", -4112)
    $df2.NumberFormat = "#,##0"
    $df3 = $pt2.AddDataField($pt2.PivotFields("engagement_events"), "Avg Events/User", -4106)
    $df3.NumberFormat = "#,##0.0"

    $sc1 = $wb.SlicerCaches.Add2($pt, "user_type_label")
    $sc1.PivotTables.AddPivotTable($pt2)
    $sc1.Slicers.Add($wsPiv, [System.Reflection.Missing]::Value, "slUserType", "User Type", 60, 560, 150, 120) | Out-Null

    $sc2 = $wb.SlicerCaches.Add2($pt, "company_size")
    $sc2.PivotTables.AddPivotTable($pt2)
    $sc2.Slicers.Add($wsPiv, [System.Reflection.Missing]::Value, "slCompanySize", "Company Size", 60, 725, 165, 140) | Out-Null

    $wsPiv.Columns.AutoFit() | Out-Null

    # 2. Polish all 6 Dashboard charts natively via Excel COM
    $wsDash = $wb.Sheets.Item("Dashboard")
    $idx = 0
    foreach ($co in $wsDash.ChartObjects()) {
        $idx++
        $ch = $co.Chart
        $ch.SetElement(2) # msoElementChartTitleAboveChart
        $ch.ChartTitle.Format.TextFrame2.TextRange.Font.Size = 11
        $ch.ChartTitle.Format.TextFrame2.TextRange.Font.Bold = -1
        $ch.HasAxis(2) | Out-Null
        if ($ch.HasLegend) {
            $ch.SetElement(104) # msoElementLegendBottom (non-overlapping)
            $ch.Legend.IncludeInLayout = $true
        }
        $co.RoundedCorners = $true
        $ch.ChartArea.Border.LineStyle = 1
        $ch.ChartArea.Border.Color = 0xECE1D9 # subtle #D9E1EC in BGR
        foreach ($ser in $ch.SeriesCollection()) {
            if ($ser.HasDataLabels) {
                $dl = $ser.DataLabels()
                $dl.ShowValue = $true
                $dl.ShowCategoryName = $false
                $dl.ShowSeriesName = $false
                $dl.ShowLegendKey = $false
                $dl.ShowPercentage = $false
                $dl.Font.Size = 9
                $dl.Font.Bold = $true
            }
        }
        # Clean horizontal alignment: left column A..I, right column J..R
        if ($idx -in 1, 3, 5) {
            $co.Left = $wsDash.Range("A1").Left + 4
            $co.Width = $wsDash.Range("A1:I1").Width - 10
        } else {
            $co.Left = $wsDash.Range("J1").Left + 6
            $co.Width = $wsDash.Range("J1:R1").Width - 10
        }
    }

    # Ensure crisp axis bounds on Bar/Line charts
    $wsDash.ChartObjects(1).Chart.Axes(2).MinimumScale = 0
    $wsDash.ChartObjects(1).Chart.Axes(2).MaximumScale = 3600
    $wsDash.ChartObjects(2).Chart.Axes(2).MinimumScale = 0
    $wsDash.ChartObjects(2).Chart.Axes(2).MaximumScale = 2600
    $wsDash.ChartObjects(3).Chart.Axes(2).MinimumScale = 0
    $wsDash.ChartObjects(3).Chart.Axes(2).MaximumScale = 1.18
    $wsDash.ChartObjects(4).Chart.Axes(2).MinimumScale = 0
    $wsDash.ChartObjects(4).Chart.Axes(2).MaximumScale = 8600
    $wsDash.ChartObjects(5).Chart.Axes(2).MinimumScale = 0.20
    $wsDash.ChartObjects(5).Chart.Axes(2).MaximumScale = 0.58
    $wsDash.ChartObjects(6).Chart.Axes(2).MinimumScale = 0
    $wsDash.ChartObjects(6).Chart.Axes(2).MaximumScale = 0.36

    # 3. Formula error audit across ALL sheets
    $errCount = 0
    foreach ($sh in $wb.Sheets) {
        if ($sh.Name -eq "User_Data") { continue }
        $vals = $sh.UsedRange.Value2
        if ($vals -is [System.Array]) {
            for ($r = 1; $r -le $vals.GetLength(0); $r++) {
                for ($c = 1; $c -le $vals.GetLength(1); $c++) {
                    $v = $vals.GetValue($r, $c)
                    if ($v -is [int] -and $v -lt -2146826200) {
                        Write-Host "FORMULA ERROR on $($sh.Name)!R${r}C${c}: $v"
                        $errCount++
                    }
                }
            }
        }
    }
    Write-Host "Formula error audit: $errCount errors found."
    if ($errCount -gt 0) { throw "Formula audit failed with $errCount errors!" }

    # Print key KPI cross-check
    Write-Host "=== Excel Calculated Dashboard KPIs (vs PostgreSQL) ==="
    Write-Host "Total Registered Users: $($wsDash.Range('A5').Value2) (PG: 19066)"
    Write-Host "Engaged Users May-Aug:  $($wsDash.Range('D5').Value2) (PG: 6142)"
    Write-Host "Peak MAU (July):        $($wsDash.Range('G5').Value2) (PG: 3058)"
    Write-Host "Stickiness (Aug):       $([math]::Round($wsDash.Range('J5').Value2 * 100, 2))% (PG: 9.76%)"
    Write-Host "Onboarding Completion:  $([math]::Round($wsDash.Range('M5').Value2 * 100, 2))% (PG: 50.42%)"
    Write-Host "31+d Inactivity Rate:   $([math]::Round($wsDash.Range('P5').Value2 * 100, 2))% (PG: 65.49%)"
    Write-Host "Search Click Adoption:  $([math]::Round($wb.Sheets.Item('KPI_Glossary').Range('B11').Value2 * 100, 2))% (PG: 19.05%)"

    $wsDash.Activate()
    $wb.Save()
    $wsDash.ExportAsFixedFormat(0, $pdfPath)
}
finally {
    if ($wb) { $wb.Close($false); [System.Runtime.Interopservices.Marshal]::ReleaseComObject($wb) | Out-Null }
    if ($excel) { $excel.Quit(); [System.Runtime.Interopservices.Marshal]::ReleaseComObject($excel) | Out-Null }
    [System.GC]::Collect()
    [System.GC]::WaitForPendingFinalizers()
}

python -c "
import pypdfium2 as pdfium, os
from PIL import Image, ImageChops
pdf_path = r'$pdfPath'
png_path = r'$pngPath'
doc = pdfium.PdfDocument(pdf_path)
img = doc[0].render(scale=2.2).to_pil()
doc.close()
os.remove(pdf_path)
# Auto-trim excess white outer margin with slight breathing room
bg = Image.new(img.mode, img.size, (255, 255, 255))
diff = ImageChops.difference(img, bg)
bbox = diff.getbbox()
if bbox:
    pad = 28
    crop_box = (max(0, bbox[0]-pad), max(0, bbox[1]-pad), min(img.width, bbox[2]+pad), min(img.height, bbox[3]+pad))
    img = img.crop(crop_box)
img.save(png_path)
print('Saved clean trimmed PNG:', png_path, img.size, os.path.getsize(png_path), 'bytes')
"
