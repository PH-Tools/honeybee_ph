# Phius Multifamily Calculator rows

Each comma separates columns in the non-residential rows. To keep the five
program columns and eight room columns aligned, the workbook uses a semicolon
for each comma in a Non-Res Program or PH Space name. For example,
`Office, North` appears as `Office; North` in both rows.

The calculator looks up loads by program name. If a program already uses
`Office; North` with different loads, the converted name gets a free suffix
such as `Office; North (2)`. Add all programs to
`PhiusNonResProgramCollection` before writing the program and room rows so
the names agree. The source Honeybee model keeps its original names.
