Attribute VB_Name = "BuildWorkbook"
' Builds excel/Retail_Store_Workbook.xlsx: Power Query connections to the CSV marts on GitHub,
' a one-page store report driven by a store picker, a PivotTable with slicers, and charts.
' Run once in a blank workbook (Alt+F11, Insert > Module, paste, F5), then save as .xlsx.
' Number formats use \$ so the dollar sign survives any Windows region setting.
Option Explicit

Const BASE As String = "https://raw.githubusercontent.com/wasifehsan786/Retail-Sales-Analytics/main/data/marts/"
Const HEADER As Long = &H13100E    ' #0E1013 header band
Const INK As Long = &HE1E8EC       ' #ECE8E1 text
Const MUTED As Long = &HABA19B     ' #9BA1AB secondary text
Const SOFT As Long = &H5AA3C9      ' #C9A35A gold text on the header band
Const ACTUAL As Long = &H32A1F0    ' #F0A132 actual sales
Const LY As Long = &H82766E        ' #6E7682 last year
Const FCST As Long = &HC6B63F      ' #3FB6C6 forecast
Const BAND As Long = &H857A2C      ' #2C7A85 forecast range
Const POS As Long = &H88C256       ' #56C288 better
Const NEG As Long = &H5E6BEE       ' #EE6B5E worse
Const GRID As Long = &H443A34      ' #343A44 borders
Const BG As Long = &H1E1916        ' #16191E canvas
Const CARD As Long = &H2C2521      ' #21252C tiles and charts
Const PAPER_INK As Long = &H30241B ' #1B2430 text on the light Pivot sheet
' the same colours as the Power BI report

Private Function MQuery(file As String, types As String, Optional keep As String = "") As String
    Dim m As String
    m = "let" & vbCrLf & _
        "    Source = Csv.Document(Web.Contents(""" & BASE & file & """), [Delimiter = "","", Encoding = 65001, QuoteStyle = QuoteStyle.Csv])," & vbCrLf & _
        "    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true])," & vbCrLf & _
        "    Blanks = Table.ReplaceValue(Headers, """", null, Replacer.ReplaceValue, Table.ColumnNames(Headers))," & vbCrLf
    If keep <> "" Then
        m = m & "    Kept = Table.SelectColumns(Blanks, {" & keep & "})," & vbCrLf & _
            "    Typed = Table.TransformColumnTypes(Kept, {" & types & "}, ""en-US"")" & vbCrLf
    Else
        m = m & "    Typed = Table.TransformColumnTypes(Blanks, {" & types & "}, ""en-US"")" & vbCrLf
    End If
    MQuery = m & "in" & vbCrLf & "    Typed"
End Function

Private Function LoadQuery(qName As String, formula As String, ws As Worksheet) As ListObject
    Dim lo As ListObject
    ActiveWorkbook.Queries.Add Name:=qName, Formula:=formula
    Set lo = ws.ListObjects.Add(SourceType:=0, Source:= _
        "OLEDB;Provider=Microsoft.Mashup.OleDb.1;Data Source=$Workbook$;Location=" & qName & ";Extended Properties=""""", _
        Destination:=ws.Range("A1"))
    With lo.QueryTable
        .CommandType = xlCmdSql
        .CommandText = Array("SELECT * FROM [" & qName & "]")
        .RefreshStyle = xlOverwriteCells
        .AdjustColumnWidth = True
        .Refresh BackgroundQuery:=False
    End With
    lo.Name = qName
    lo.TableStyle = "TableStyleLight1"
    Set LoadQuery = lo
End Function

Private Sub Label(r As Range, txt As String, Optional size As Single = 9, Optional clr As Long = MUTED, Optional bold As Boolean = False)
    r.Value = txt
    r.Font.Size = size
    r.Font.Color = clr
    r.Font.Bold = bold
End Sub

Private Function Arrows(suffix As String) As String
    ' number format: up arrow for gains, down arrow for losses, no minus sign
    Arrows = ChrW(9650) & " 0.0%""" & suffix & """;" & ChrW(9660) & " 0.0%""" & suffix & """;" & ChrW(9650) & " 0.0%""" & suffix & """"
End Function

Private Sub KpiTile(ws As Worksheet, col As String, caption As String, valueFormula As String, fmt As String, _
                    detailFormula As String, detailFmt As String, Optional signColour As Boolean = False)
    ' three rows: caption, big value, comparison line (green when up, red when down if signColour)
    Dim r As Range
    Set r = ws.Range(col & "6").Resize(3, 2)
    r.Interior.Color = CARD
    r.BorderAround LineStyle:=xlContinuous, Weight:=xlThin, Color:=GRID
    r.Rows(1).Merge: r.Rows(2).Merge: r.Rows(3).Merge
    r.HorizontalAlignment = xlCenter: r.VerticalAlignment = xlCenter
    With r.Cells(1, 1)
        .Value = UCase(caption): .Font.Size = 8: .Font.Bold = True: .Font.Color = MUTED
    End With
    With r.Cells(2, 1)
        .Formula2 = valueFormula: .NumberFormat = fmt
        .Font.Size = 20: .Font.Bold = True: .Font.Color = INK
    End With
    With r.Cells(3, 1)
        .Formula2 = detailFormula: .NumberFormat = detailFmt
        .Font.Size = 9: .Font.Color = MUTED
        If signColour Then
            .FormatConditions.Add(xlCellValue, xlGreaterEqual, "=0").Font.Color = POS
            .FormatConditions.Add(xlCellValue, xlLess, "=0").Font.Color = NEG
        End If
    End With
End Sub

Private Sub StyleChart(c As Chart, title As String)
    c.HasTitle = True
    c.ChartTitle.Text = title
    c.ChartTitle.Font.Size = 12: c.ChartTitle.Font.Bold = True: c.ChartTitle.Font.Color = INK
    c.ChartTitle.Left = 8
    c.ChartArea.Format.Line.ForeColor.RGB = GRID
    c.ChartArea.Format.Fill.ForeColor.RGB = CARD
    c.PlotArea.Format.Fill.Visible = msoFalse
    c.ChartArea.Font.Name = "Segoe UI": c.ChartArea.Font.Size = 9: c.ChartArea.Font.Color = MUTED
    c.PlotVisibleOnly = False   ' the chart data sits in hidden columns
End Sub

Sub Build()
    Dim wb As Workbook, wsR As Worksheet, wsP As Worksheet, wsS As Worksheet, wsD As Worksheet, wsW As Worksheet, wsF As Worksheet, wsH As Worksheet
    Dim loS As ListObject, loD As ListObject, loW As ListObject, loF As ListObject, loH As ListObject
    Dim pc As PivotCache, pt As PivotTable, ch As ChartObject, sc As SlicerCache, c As Variant
    Application.ScreenUpdating = False
    Set wb = ActiveWorkbook
    Application.DisplayAlerts = False
    Do While wb.Worksheets.Count > 1: wb.Worksheets(wb.Worksheets.Count).Delete: Loop
    Application.DisplayAlerts = True

    Set wsR = wb.Worksheets(1): wsR.Name = "Store Report"
    Set wsP = wb.Worksheets.Add(After:=wsR): wsP.Name = "Pivot"
    Set wsS = wb.Worksheets.Add(After:=wsP): wsS.Name = "Stores"
    Set wsD = wb.Worksheets.Add(After:=wsS): wsD.Name = "Departments"
    Set wsW = wb.Worksheets.Add(After:=wsD): wsW.Name = "Weekly"
    Set wsF = wb.Worksheets.Add(After:=wsW): wsF.Name = "Forecast"
    Set wsH = wb.Worksheets.Add(After:=wsF): wsH.Name = "Holidays"

    ' ---------- Power Query: CSV marts from the repository ----------
    Set loS = LoadQuery("Stores", MQuery("stores.csv", "{""Store"", Int64.Type}, {""Type"", type text}, {""Size"", Int64.Type}, {""Sales52w"", type number}, {""SalesPerSqFt"", type number}, {""RankPerSqFt"", Int64.Type}, {""TypeMedianPerSqFt"", type number}, {""VsTypeMedian"", type number}, {""SalesYTD2012"", type number}, {""SalesYTD2011"", type number}, {""YoYGrowth"", type number}"), wsS)
    Set loD = LoadQuery("StoreDept", MQuery("store_dept_52w.csv", "{""Store"", Int64.Type}, {""Dept"", Int64.Type}, {""Sales52w"", type number}, {""SalesYTD2012"", type number}, {""SalesYTD2011"", type number}, {""YoYGrowth"", type number}"), wsD)
    Set loW = LoadQuery("StoreWeek", MQuery("store_week.csv", "{""Store"", Int64.Type}, {""Date"", type date}, {""Year"", Int64.Type}, {""Type"", type text}, {""Holiday"", type text}, {""Sales"", type number}, {""MarkDownTotal"", type number}", _
        """Store"", ""Date"", ""Year"", ""Type"", ""Holiday"", ""Sales"", ""MarkDownTotal"""), wsW)
    Set loF = LoadQuery("Forecast", MQuery("forecast_store_next8.csv", "{""Store"", Int64.Type}, {""Date"", type date}, {""Forecast"", type number}, {""Lo80"", type number}, {""Hi80"", type number}", _
        """Store"", ""Date"", ""Forecast"", ""Lo80"", ""Hi80"""), wsF)
    Set loH = LoadQuery("HolidayLift", MQuery("holiday_lift.csv", "{""Holiday"", type text}, {""Lift"", type number}, {""Stores"", Int64.Type}, {""ShareOfStoresUp"", type number}, {""Low95"", type number}, {""High95"", type number}"), wsH)

    loS.ListColumns("Sales52w").DataBodyRange.NumberFormat = "\$#,##0"
    loS.ListColumns("SalesPerSqFt").DataBodyRange.NumberFormat = "\$#,##0"
    loS.ListColumns("VsTypeMedian").DataBodyRange.NumberFormat = "+0%;-0%"
    loS.ListColumns("YoYGrowth").DataBodyRange.NumberFormat = "+0.0%;-0.0%"
    loW.ListColumns("Date").DataBodyRange.NumberFormat = "dd mmm yyyy"
    loW.ListColumns("Sales").DataBodyRange.NumberFormat = "\$#,##0"
    loF.ListColumns("Date").DataBodyRange.NumberFormat = "dd mmm yyyy"
    loH.ListColumns("Lift").DataBodyRange.NumberFormat = "+0%;-0%"

    ' ---------- Store Report (one page, driven by the store picker) ----------
    Dim i As Integer
    With wsR
        ActiveWindow.DisplayGridlines = False
        ActiveWindow.Zoom = 90
        .Cells.Font.Name = "Segoe UI"
        .Cells.Interior.Color = BG
        .Cells.Font.Color = INK
        .Columns("A").ColumnWidth = 2
        .Columns("B:M").ColumnWidth = 12.3
        .Columns("N").ColumnWidth = 2

        ' header band
        With .Range("A1:N3")
            .Interior.Color = HEADER
        End With
        .Rows(1).RowHeight = 8: .Rows(2).RowHeight = 30: .Rows(3).RowHeight = 20: .Rows(4).RowHeight = 10
        Label .Range("B2"), "Store Report", 20, vbWhite, True
        Label .Range("B3"), "Walmart " & ChrW(183) & " one store: history, position and the next 8 weeks " & ChrW(183) & " data to 26 Oct 2012", 9, SOFT
        Label .Range("J2"), "PICK A STORE  " & ChrW(9658), 9, SOFT, True
        .Range("J2").HorizontalAlignment = xlRight
        .Range("K2:L2").Merge
        .Range("K2").Value = 20
        With .Range("K2:L2")
            .Font.Size = 14: .Font.Bold = True: .Font.Color = INK
            .Interior.Color = CARD: .HorizontalAlignment = xlCenter
            .BorderAround LineStyle:=xlContinuous, Weight:=xlThin, Color:=SOFT
            .Validation.Delete
            .Validation.Add Type:=xlValidateList, Formula1:="=INDIRECT(""Stores[Store]"")"
        End With
        wb.Names.Add Name:="SelStore", RefersTo:="='Store Report'!$K$2"
        .Range("K3:L3").Merge
        .Range("K3").Formula2 = "=""Type ""&XLOOKUP(SelStore,Stores[Store],Stores[Type])&"" ""&CHAR(183)&"" ""&TEXT(XLOOKUP(SelStore,Stores[Store],Stores[Size]),""#,##0"")&"" sq ft"""
        .Range("K3").Font.Size = 9: .Range("K3").Font.Color = SOFT: .Range("K3").HorizontalAlignment = xlCenter

        ' KPI tiles
        .Rows(5).RowHeight = 4: .Rows(6).RowHeight = 18: .Rows(7).RowHeight = 32: .Rows(8).RowHeight = 18: .Rows(9).RowHeight = 10
        KpiTile wsR, "B", "Sales, last 52 weeks", "=XLOOKUP(SelStore,Stores[Store],Stores[Sales52w])", "\$#,##0.0,,""M""", _
            "=XLOOKUP(SelStore,Stores[Store],Stores[YoYGrowth])", Arrows(" vs 2011"), True
        KpiTile wsR, "D", "Sales per sq ft", "=XLOOKUP(SelStore,Stores[Store],Stores[SalesPerSqFt])", "\$#,##0", _
            "=XLOOKUP(SelStore,Stores[Store],Stores[VsTypeMedian])", Replace(Arrows(" vs type median"), "0.0%", "0%"), True
        KpiTile wsR, "F", "Rank (per sq ft)", "=""#""&XLOOKUP(SelStore,Stores[Store],Stores[RankPerSqFt])&"" of 45""", "@", _
            "=""#""&(COUNTIFS(Stores[Type],XLOOKUP(SelStore,Stores[Store],Stores[Type]),Stores[SalesPerSqFt],"">""&XLOOKUP(SelStore,Stores[Store],Stores[SalesPerSqFt]))+1)&"" of ""&COUNTIFS(Stores[Type],XLOOKUP(SelStore,Stores[Store],Stores[Type]))&"" in its type""", "@"
        KpiTile wsR, "H", "Avg weekly sales 2012", "=AVERAGEIFS(StoreWeek[Sales],StoreWeek[Store],SelStore,StoreWeek[Year],2012)", "\$#,##0.00,,""M""", _
            "=XLOOKUP(SelStore,Stores[Store],Stores[YoYGrowth])", Arrows(" vs 2011 (Jan" & ChrW(8211) & "Oct)"), True
        KpiTile wsR, "J", "Next 8 weeks forecast", "=SUM(FILTER(Forecast[Forecast],Forecast[Store]=SelStore))", "\$#,##0.0,,""M""", _
            "=SUM(FILTER(Forecast[Forecast],Forecast[Store]=SelStore))/SUMIFS(StoreWeek[Sales],StoreWeek[Store],SelStore,StoreWeek[Date],"">=""&DATE(2011,11,4),StoreWeek[Date],""<=""&DATE(2011,12,23))-1", _
            Arrows(" vs same weeks 2011"), True
        KpiTile wsR, "L", "Status", "=LET(g,XLOOKUP(SelStore,Stores[Store],Stores[YoYGrowth]),v,XLOOKUP(SelStore,Stores[Store],Stores[VsTypeMedian]),IF(AND(g<0,v<0),""Needs attention"",IF(g<0,""Declining"",""Growing"")))", "@", _
            "=""Growth and productivity vs type""", "@"
        .Range("L7").Font.Size = 14
        .Range("L7").FormatConditions.Add(xlCellValue, xlEqual, "=""Growing""").Font.Color = POS
        .Range("L7").FormatConditions.Add(xlCellValue, xlEqual, "=""Declining""").Font.Color = ACTUAL
        .Range("L7").FormatConditions.Add(xlCellValue, xlEqual, "=""Needs attention""").Font.Color = NEG

        ' chart data: last 52 weeks + next 8 (hidden columns P:U), top 10 departments (W:X)
        Label .Range("P1"), "Chart data", 8, MUTED
        .Range("P2").Formula2 = "=SEQUENCE(60,1,DATE(2011,11,4),7)"
        .Range("Q2").Formula2 = "=MAP(P2#,LAMBDA(d,IF(d>DATE(2012,10,26),NA(),SUMIFS(StoreWeek[Sales],StoreWeek[Store],SelStore,StoreWeek[Date],d))))"
        .Range("R2").Formula2 = "=MAP(P2#,LAMBDA(d,SUMIFS(StoreWeek[Sales],StoreWeek[Store],SelStore,StoreWeek[Date],d-364)))"
        .Range("S2").Formula2 = "=MAP(P2#,LAMBDA(d,XLOOKUP(1,(Forecast[Store]=SelStore)*(Forecast[Date]=d),Forecast[Forecast],NA())))"
        .Range("T2").Formula2 = "=MAP(P2#,LAMBDA(d,XLOOKUP(1,(Forecast[Store]=SelStore)*(Forecast[Date]=d),Forecast[Lo80],NA())))"
        .Range("U2").Formula2 = "=MAP(P2#,LAMBDA(d,XLOOKUP(1,(Forecast[Store]=SelStore)*(Forecast[Date]=d),Forecast[Hi80],NA())))"
        .Range("P2:P61").NumberFormat = "d mmm yy"
        .Range("W2").Formula2 = "=""Dept ""&TAKE(SORTBY(FILTER(StoreDept[Dept],StoreDept[Store]=SelStore),FILTER(StoreDept[Sales52w],StoreDept[Store]=SelStore),-1),10)"
        .Range("X2").Formula2 = "=TAKE(SORT(FILTER(StoreDept[Sales52w],StoreDept[Store]=SelStore),,-1),10)"
        .Columns("P:X").Hidden = True

        ' weekly sales, last year and forecast
        Set ch = .ChartObjects.Add(.Range("B10").Left, .Range("B10").Top, .Range("B10:I10").Width, 270)
        With ch.Chart
            .ChartType = xlLine
            Do While .SeriesCollection.Count > 0: .SeriesCollection(1).Delete: Loop
            For i = 1 To 2
                With .SeriesCollection.NewSeries
                    .Name = IIf(i = 1, "80% low", "80% high"): .XValues = wsR.Range("P2:P61")
                    .Values = wsR.Range(IIf(i = 1, "T2:T61", "U2:U61"))
                    .Format.Line.ForeColor.RGB = BAND: .Format.Line.Weight = 1.25
                End With
            Next i
            With .SeriesCollection.NewSeries
                .Name = "Forecast": .XValues = wsR.Range("P2:P61"): .Values = wsR.Range("S2:S61")
                .Format.Line.ForeColor.RGB = FCST: .Format.Line.Weight = 2.25
            End With
            With .SeriesCollection.NewSeries
                .Name = "Year before": .XValues = wsR.Range("P2:P61"): .Values = wsR.Range("R2:R61")
                .Format.Line.ForeColor.RGB = LY: .Format.Line.Weight = 1.5: .Format.Line.DashStyle = msoLineDash
            End With
            With .SeriesCollection.NewSeries
                .Name = "Actual": .XValues = wsR.Range("P2:P61"): .Values = wsR.Range("Q2:Q61")
                .Format.Line.ForeColor.RGB = ACTUAL: .Format.Line.Weight = 2.25
            End With
            StyleChart ch.Chart, "Weekly sales: last 52 weeks, the year before and the next 8 weeks"
            .HasLegend = True: .Legend.Position = xlLegendPositionTop: .Legend.Font.Size = 9
            .Axes(xlValue).TickLabels.NumberFormat = "\$#,##0.0,,""M"""
            .Axes(xlValue).MajorGridlines.Format.Line.ForeColor.RGB = GRID
            .Axes(xlValue).Format.Line.Visible = msoFalse
            .Legend.Font.Color = MUTED
            .Axes(xlCategory).CategoryType = xlTimeScale
            .Axes(xlCategory).BaseUnit = xlDays
            .Axes(xlCategory).MajorUnitScale = xlMonths
            .Axes(xlCategory).MajorUnit = 2
            .Axes(xlCategory).TickLabels.NumberFormat = "mmm yy"
            .Axes(xlCategory).TickLabels.Orientation = xlHorizontal
            .Axes(xlCategory).Format.Line.ForeColor.RGB = GRID
        End With

        ' top 10 departments
        Set ch = .ChartObjects.Add(.Range("J10").Left, .Range("J10").Top, .Range("J10:M10").Width, 270)
        With ch.Chart
            .ChartType = xlBarClustered
            Do While .SeriesCollection.Count > 0: .SeriesCollection(1).Delete: Loop
            With .SeriesCollection.NewSeries
                .Name = "Sales, 52 weeks": .XValues = wsR.Range("W2:W11"): .Values = wsR.Range("X2:X11")
                .Format.Fill.ForeColor.RGB = ACTUAL
                .HasDataLabels = True
                .DataLabels.NumberFormat = "\$#,##0.0,,""M""": .DataLabels.Font.Size = 9: .DataLabels.Font.Color = INK
            End With
            .ChartGroups(1).GapWidth = 60
            StyleChart ch.Chart, "Top 10 departments, last 52 weeks"
            .HasLegend = False
            .Axes(xlCategory).ReversePlotOrder = True
            .Axes(xlCategory).Format.Line.ForeColor.RGB = GRID
            .Axes(xlValue).Delete
            .Axes(xlValue).MajorGridlines.Delete
        End With

        ' tables under the charts (row 31 onwards)
        Dim t As Long: t = 31
        Label .Range("B" & t), "Department detail", 12, INK, True
        .Range("B" & t + 1 & ":F" & t + 1).Value = Array("Department", "Sales, 52 wks", "Share", "vs 2011", "")
        Label .Range("G" & t), "Against other stores", 12, INK, True
        .Range("G" & t + 1 & ":J" & t + 1).Value = Array("", "", "This store", "Type median")
        Label .Range("K" & t), "Chain holiday lift", 12, INK, True
        .Range("K" & t + 1 & ":M" & t + 1).Value = Array("Holiday", "", "Lift")
        For Each c In Array("B" & t + 1 & ":E" & t + 1, "G" & t + 1 & ":J" & t + 1, "K" & t + 1 & ":M" & t + 1)
            With .Range(c)
                .Font.Size = 9: .Font.Bold = True: .Font.Color = MUTED
                .Borders(xlEdgeBottom).Color = GRID
            End With
        Next c
        .Range("B" & t + 2).Formula2 = "=W2#"
        .Range("C" & t + 2).Formula2 = "=X2#"
        .Range("D" & t + 2).Formula2 = "=C" & t + 2 & "#/SUMIFS(StoreDept[Sales52w],StoreDept[Store],SelStore)"
        .Range("E" & t + 2).Formula2 = "=XLOOKUP(SelStore&""|""&SUBSTITUTE(B" & t + 2 & "#,""Dept "",""""),StoreDept[Store]&""|""&StoreDept[Dept],StoreDept[YoYGrowth])"
        .Range("C" & t + 2 & ":C" & t + 11).NumberFormat = "\$#,##0"
        .Range("D" & t + 2 & ":D" & t + 11).NumberFormat = "0.0%"
        .Range("E" & t + 2 & ":E" & t + 11).NumberFormat = Arrows("")
        .Range("E" & t + 2 & ":E" & t + 11).FormatConditions.Add(xlCellValue, xlGreaterEqual, "=0").Font.Color = POS
        .Range("E" & t + 2 & ":E" & t + 11).FormatConditions.Add(xlCellValue, xlLess, "=0").Font.Color = NEG
        With .Range("D" & t + 2 & ":D" & t + 11).FormatConditions.AddDatabar
            .BarColor.Color = LY
            .BarFillType = xlDataBarFillSolid
        End With
        .Range("B" & t + 2 & ":E" & t + 11).Font.Size = 10
        .Range("B" & t + 2 & ":E" & t + 11).Borders(xlInsideHorizontal).Color = GRID

        .Range("G" & t + 2).Value = "Sales per sq ft"
        .Range("I" & t + 2).Formula2 = "=XLOOKUP(SelStore,Stores[Store],Stores[SalesPerSqFt])"
        .Range("J" & t + 2).Formula2 = "=XLOOKUP(SelStore,Stores[Store],Stores[TypeMedianPerSqFt])"
        .Range("I" & t + 2 & ":J" & t + 2).NumberFormat = "\$#,##0"
        .Range("G" & t + 3).Value = "Thanksgiving week"
        .Range("I" & t + 3).Formula2 = "=XLOOKUP(1,(Forecast[Store]=SelStore)*(Forecast[Date]=DATE(2012,11,23)),Forecast[Forecast])"
        .Range("G" & t + 4).Value = "Pre-Christmas week"
        .Range("I" & t + 4).Formula2 = "=XLOOKUP(1,(Forecast[Store]=SelStore)*(Forecast[Date]=DATE(2012,12,21)),Forecast[Forecast])"
        .Range("J" & t + 3).Value = "forecast": .Range("J" & t + 4).Value = "forecast"
        .Range("J" & t + 3 & ":J" & t + 4).Font.Color = MUTED
        .Range("I" & t + 3 & ":I" & t + 4).NumberFormat = "\$#,##0"
        .Range("G" & t + 2 & ":J" & t + 4).Font.Size = 10
        .Range("I" & t + 2 & ":I" & t + 4).Font.Bold = True
        .Range("G" & t + 2 & ":J" & t + 4).Borders(xlInsideHorizontal).Color = GRID

        .Range("K" & t + 2).Formula2 = "=SORTBY(HolidayLift[Holiday],HolidayLift[Lift],-1)"
        .Range("M" & t + 2).Formula2 = "=SORT(HolidayLift[Lift],,-1)"
        .Range("M" & t + 2 & ":M" & t + 7).NumberFormat = "+0%;-0%"
        .Range("M" & t + 2 & ":M" & t + 7).FormatConditions.Add(xlCellValue, xlGreaterEqual, "=0").Font.Color = POS
        .Range("M" & t + 2 & ":M" & t + 7).FormatConditions.Add(xlCellValue, xlLess, "=0").Font.Color = NEG
        .Range("K" & t + 2 & ":M" & t + 7).Font.Size = 10
        .Range("K" & t + 2 & ":M" & t + 7).Borders(xlInsideHorizontal).Color = GRID

        .PageSetup.Orientation = xlLandscape
        .PageSetup.Zoom = False
        .PageSetup.FitToPagesWide = 1
        .PageSetup.FitToPagesTall = 1
        .PageSetup.PrintArea = "$A$1:$N$" & t + 12
    End With

    ' ---------- Pivot with slicers ----------
    Set pc = wb.PivotCaches.Create(SourceType:=xlDatabase, SourceData:="StoreWeek")
    Set pt = pc.CreatePivotTable(TableDestination:=wsP.Range("B6"), TableName:="SalesByStoreYear")
    With pt
        .PivotFields("Store").Orientation = xlRowField
        .PivotFields("Year").Orientation = xlColumnField
        With .AddDataField(.PivotFields("Sales"), "Sales ", xlSum)
            .NumberFormat = "\$#,##0"
        End With
        .RowAxisLayout xlTabularRow
        .TableStyle2 = "PivotStyleLight16"
        .ShowTableStyleRowStripes = True
    End With
    wsP.Activate
    ActiveWindow.DisplayGridlines = False
    wsP.Cells.Font.Name = "Segoe UI"
    Label wsP.Range("B2"), "Sales by store and year", 18, PAPER_INK, True
    Label wsP.Range("B3"), "Use the slicers to narrow by store type or holiday week", 9, MUTED
    Set sc = wb.SlicerCaches.Add2(pt, "Type")
    sc.Slicers.Add wsP, , "slType", "Store type", wsP.Range("H6").Top, wsP.Range("H6").Left, 150, 120
    Set sc = wb.SlicerCaches.Add2(pt, "Holiday")
    sc.Slicers.Add wsP, , "slHoliday", "Holiday week", wsP.Range("H6").Top + 130, wsP.Range("H6").Left, 150, 200
    Set sc = wb.SlicerCaches.Add2(pt, "Year")
    sc.Slicers.Add wsP, , "slYear", "Year", wsP.Range("H6").Top, wsP.Range("H6").Left + 160, 120, 120

    ' ---------- tidy ----------
    Dim ws As Variant
    For Each ws In Array(wsS, wsD, wsW, wsF, wsH)
        ws.Tab.Color = GRID
    Next ws
    wsR.Tab.Color = ACTUAL
    wsP.Tab.Color = FCST
    wb.Queries.FastCombine = True
    wsR.Activate
    wsR.Range("K2").Select
    Application.ScreenUpdating = True
End Sub
