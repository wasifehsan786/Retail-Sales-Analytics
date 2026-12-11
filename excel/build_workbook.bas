Attribute VB_Name = "BuildWorkbook"
' Builds excel/Retail_Store_Workbook.xlsx: Power Query connections to the CSV marts on GitHub,
' a one-page store report driven by a store picker, a PivotTable with slicers, and charts.
' Run once in a blank workbook (Alt+F11, Insert > Module, paste, F5), then save as .xlsx.
' Number formats use \$ so the dollar sign survives any Windows region setting.
Option Explicit

Const BASE As String = "https://raw.githubusercontent.com/wasifehsan786/Retail-Sales-Analytics/main/data/marts/"
Const INK As Long = &H372A1F      ' #1F2A37 (BGR)
Const MUTED As Long = &H85776B    ' #6B7785
Const BLUE As Long = &HB26F1F     ' #1F6FB2
Const BLUE_LIGHT As Long = &HE4C39C
Const AMBER As Long = &H3DA3E8
Const GRID As Long = &HEEE9E6
Const BG As Long = &HF8F6F4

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

Private Sub KpiTile(ws As Worksheet, addr As String, caption As String, formula As String, fmt As String)
    Dim r As Range
    Set r = ws.Range(addr)
    r.Cells(1, 1).Resize(1, 2).Merge
    r.Cells(2, 1).Resize(1, 2).Merge
    Label r.Cells(1, 1), caption, 9, MUTED
    r.Cells(2, 1).Formula2 = formula
    r.Cells(2, 1).NumberFormat = fmt
    r.Cells(2, 1).Font.Size = 20
    r.Cells(2, 1).Font.Bold = True
    r.Cells(2, 1).Font.Color = BLUE
    r.Cells(2, 1).HorizontalAlignment = xlLeft
    With r.Cells(1, 1).Resize(2, 2)
        .Interior.Color = vbWhite
        .Borders(xlEdgeLeft).Color = BLUE: .Borders(xlEdgeLeft).Weight = xlThick
        .Borders(xlEdgeBottom).Color = GRID: .Borders(xlEdgeTop).Color = GRID: .Borders(xlEdgeRight).Color = GRID
    End With
End Sub

Sub Build()
    Dim wb As Workbook, wsR As Worksheet, wsP As Worksheet, wsS As Worksheet, wsD As Worksheet, wsW As Worksheet, wsF As Worksheet, wsH As Worksheet
    Dim loS As ListObject, loD As ListObject, loW As ListObject, loF As ListObject, loH As ListObject
    Dim pc As PivotCache, pt As PivotTable, ch As ChartObject, sc As SlicerCache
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
    With wsR
        ActiveWindow.DisplayGridlines = False
        .Cells.Font.Name = "Segoe UI"
        .Cells.Interior.Color = BG
        .Columns("A").ColumnWidth = 2
        .Columns("B:M").ColumnWidth = 12.5
        .Columns("H").ColumnWidth = 26
        Label .Range("B2"), "Store Report", 20, INK, True
        Label .Range("B3"), "Walmart stores - last 52 weeks to 26 Oct 2012 - pick a store", 9, MUTED
        Label .Range("K2"), "Store", 9, MUTED
        .Range("L2").Value = 20
        With .Range("L2")
            .Font.Size = 16: .Font.Bold = True: .Font.Color = vbWhite
            .Interior.Color = BLUE: .HorizontalAlignment = xlCenter
            .Validation.Delete
            .Validation.Add Type:=xlValidateList, Formula1:="=INDIRECT(""Stores[Store]"")"
        End With
        wb.Names.Add Name:="SelStore", RefersTo:="='Store Report'!$L$2"
        .Range("L3").Formula2 = "=""Type ""&XLOOKUP(SelStore,Stores[Store],Stores[Type])&"" - ""&TEXT(XLOOKUP(SelStore,Stores[Store],Stores[Size]),""#,##0"")&"" sq ft"""
        .Range("L3").Font.Size = 9: .Range("L3").Font.Color = MUTED: .Range("L3").HorizontalAlignment = xlCenter

        KpiTile wsR, "B5", "Sales, 52 weeks", "=XLOOKUP(SelStore,Stores[Store],Stores[Sales52w])", "\$#,##0.0,,""M"""
        KpiTile wsR, "E5", "Sales per sq ft", "=XLOOKUP(SelStore,Stores[Store],Stores[SalesPerSqFt])", "\$#,##0"
        KpiTile wsR, "H5", "Rank of 45 (per sq ft)", "=XLOOKUP(SelStore,Stores[Store],Stores[RankPerSqFt])", "0"
        KpiTile wsR, "K5", "Growth 2012 vs 2011", "=XLOOKUP(SelStore,Stores[Store],Stores[YoYGrowth])", "+0.0%;-0.0%"
        .Range("B5:L6").RowHeight = 24
        .Rows(6).RowHeight = 34

        ' weekly sales helper (fixed 143 rows) for the chart
        Label .Range("O1"), "Chart data", 8, MUTED
        .Range("O2").Formula2 = "=FILTER(StoreWeek[Date],StoreWeek[Store]=SelStore)"
        .Range("P2").Formula2 = "=FILTER(StoreWeek[Sales],StoreWeek[Store]=SelStore)"
        .Range("O2:O144").NumberFormat = "dd mmm yy"
        .Range("R2").Formula2 = "=FILTER(Forecast[Date],Forecast[Store]=SelStore)"
        .Range("S2").Formula2 = "=FILTER(Forecast[Forecast],Forecast[Store]=SelStore)"
        .Range("T2").Formula2 = "=FILTER(Forecast[Lo80],Forecast[Store]=SelStore)"
        .Range("U2").Formula2 = "=FILTER(Forecast[Hi80],Forecast[Store]=SelStore)"
        .Range("R2:R9").NumberFormat = "dd mmm"
        .Columns("O:U").Hidden = True

        Set ch = .ChartObjects.Add(.Range("B9").Left, .Range("B9").Top, .Range("B9:H9").Width, 230)
        With ch.Chart
            .PlotVisibleOnly = False   ' the chart data sits in hidden columns
            .ChartType = xlLine
            Do While .SeriesCollection.Count > 0: .SeriesCollection(1).Delete: Loop
            With .SeriesCollection.NewSeries
                .Name = "Weekly sales"
                .XValues = wsR.Range("O2:O144")
                .Values = wsR.Range("P2:P144")
                .Format.Line.ForeColor.RGB = BLUE
                .Format.Line.Weight = 1.75
            End With
            .HasTitle = True: .ChartTitle.Text = "Weekly sales: Thanksgiving and pre-Christmas peaks"
            .ChartTitle.Font.Size = 11: .ChartTitle.Font.Color = INK
            .HasLegend = False
            .Axes(xlValue).TickLabels.NumberFormat = "\$#,##0.0,,""M"""
            .Axes(xlValue).MajorGridlines.Format.Line.ForeColor.RGB = GRID
            .Axes(xlCategory).TickLabelSpacing = 13
            .ChartArea.Format.Line.Visible = msoFalse
        End With

        Set ch = .ChartObjects.Add(.Range("I9").Left, .Range("I9").Top, .Range("I9:L9").Width, 230)
        With ch.Chart
            .PlotVisibleOnly = False   ' the chart data sits in hidden columns
            .ChartType = xlLineMarkers
            Do While .SeriesCollection.Count > 0: .SeriesCollection(1).Delete: Loop
            With .SeriesCollection.NewSeries
                .Name = "Forecast": .XValues = wsR.Range("R2:R9"): .Values = wsR.Range("S2:S9")
                .Format.Line.ForeColor.RGB = BLUE: .MarkerStyle = xlMarkerStyleCircle: .MarkerSize = 5
            End With
            With .SeriesCollection.NewSeries
                .Name = "Low (80%)": .XValues = wsR.Range("R2:R9"): .Values = wsR.Range("T2:T9")
                .Format.Line.ForeColor.RGB = BLUE_LIGHT: .Format.Line.DashStyle = msoLineDash: .MarkerStyle = xlMarkerStyleNone
            End With
            With .SeriesCollection.NewSeries
                .Name = "High (80%)": .XValues = wsR.Range("R2:R9"): .Values = wsR.Range("U2:U9")
                .Format.Line.ForeColor.RGB = BLUE_LIGHT: .Format.Line.DashStyle = msoLineDash: .MarkerStyle = xlMarkerStyleNone
            End With
            .HasTitle = True: .ChartTitle.Text = "Next 8 weeks (80% range)"
            .ChartTitle.Font.Size = 11: .ChartTitle.Font.Color = INK
            .HasLegend = True: .Legend.Position = xlLegendPositionBottom
            .Axes(xlValue).TickLabels.NumberFormat = "\$#,##0.0,,""M"""
            .Axes(xlValue).MajorGridlines.Format.Line.ForeColor.RGB = GRID
            .ChartArea.Format.Line.Visible = msoFalse
        End With

        ' top 10 departments for the store
        Label .Range("B26"), "Top 10 departments, last 52 weeks", 11, INK, True
        .Range("B27:E27").Value = Array("Dept", "Sales", "Share", "Growth 2012")
        .Range("B27:E27").Font.Color = MUTED: .Range("B27:E27").Font.Size = 9
        .Range("B27:E27").Borders(xlEdgeBottom).Color = GRID
        .Range("B28").Formula2 = "=TAKE(SORTBY(FILTER(StoreDept[Dept],StoreDept[Store]=SelStore),FILTER(StoreDept[Sales52w],StoreDept[Store]=SelStore),-1),10)"
        .Range("C28").Formula2 = "=XLOOKUP(SelStore&""|""&B28#,StoreDept[Store]&""|""&StoreDept[Dept],StoreDept[Sales52w])"
        .Range("D28").Formula2 = "=C28#/SUMIFS(StoreDept[Sales52w],StoreDept[Store],SelStore)"
        .Range("E28").Formula2 = "=XLOOKUP(SelStore&""|""&B28#,StoreDept[Store]&""|""&StoreDept[Dept],StoreDept[YoYGrowth])"
        .Range("C28:C37").NumberFormat = "\$#,##0"
        .Range("D28:D37").NumberFormat = "0.0%"
        .Range("E28:E37").NumberFormat = "+0.0%;-0.0%"
        With .Range("C28:C37").FormatConditions.AddDatabar
            .BarColor.Color = BLUE_LIGHT
            .BarFillType = xlDataBarFillSolid
        End With
        With .Range("E28:E37").FormatConditions
            .Add(xlCellValue, xlLess, "0").Font.Color = RGB(200, 85, 61)
        End With

        ' store against its type and the chain
        Label .Range("H26"), "Compared with other stores", 11, INK, True
        .Range("H27:J27").Value = Array("", "This store", "Type median")
        .Range("H27:J27").Font.Color = MUTED: .Range("H27:J27").Font.Size = 9
        .Range("H27:J27").Borders(xlEdgeBottom).Color = GRID
        .Range("H28").Value = "Sales per sq ft"
        .Range("I28").Formula2 = "=XLOOKUP(SelStore,Stores[Store],Stores[SalesPerSqFt])"
        .Range("J28").Formula2 = "=XLOOKUP(SelStore,Stores[Store],Stores[TypeMedianPerSqFt])"
        .Range("I28:J28").NumberFormat = "\$#,##0"
        .Range("H29").Value = "Gap to type median"
        .Range("I29").Formula2 = "=XLOOKUP(SelStore,Stores[Store],Stores[VsTypeMedian])"
        .Range("I29").NumberFormat = "+0%;-0%"
        .Range("H30").Value = "Next 8 weeks forecast"
        .Range("I30").Formula2 = "=SUM(FILTER(Forecast[Forecast],Forecast[Store]=SelStore))"
        .Range("I30").NumberFormat = "\$#,##0"
        .Range("H31").Value = "Thanksgiving week forecast"
        .Range("I31").Formula2 = "=XLOOKUP(DATE(2012,11,23),FILTER(Forecast[Date],Forecast[Store]=SelStore),FILTER(Forecast[Forecast],Forecast[Store]=SelStore))"
        .Range("I31").NumberFormat = "\$#,##0"
        .Range("H32").Value = "Pre-Christmas week forecast"
        .Range("I32").Formula2 = "=XLOOKUP(DATE(2012,12,21),FILTER(Forecast[Date],Forecast[Store]=SelStore),FILTER(Forecast[Forecast],Forecast[Store]=SelStore))"
        .Range("I32").NumberFormat = "\$#,##0"
        .Range("H28:H32").Font.Color = INK
        .Range("I28:I32").Font.Bold = True

        ' chain holiday lift for planning
        Label .Range("H34"), "Chain holiday lift", 11, INK, True
        .Range("H35").Formula2 = "=SORTBY(HolidayLift[[Holiday]:[Lift]],HolidayLift[Lift],-1)"
        .Range("I35:I40").NumberFormat = "+0%;-0%"

        .PageSetup.Orientation = xlLandscape
        .PageSetup.Zoom = False
        .PageSetup.FitToPagesWide = 1
        .PageSetup.FitToPagesTall = 1
        .PageSetup.PrintArea = "$B$2:$L$41"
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
    Label wsP.Range("B2"), "Sales by store and year", 16, INK, True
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
    wsR.Tab.Color = BLUE
    wsP.Tab.Color = AMBER
    wb.Queries.FastCombine = True
    wsR.Activate
    wsR.Range("L2").Select
    Application.ScreenUpdating = True
End Sub
