# Read-only inventory of published survey aggregates
File: hbs_expenditure.parquet
SHA-256: d0b6a338397f7ff9368ae6836437d00e3a276fee4c2491eed051e06cbd49742c
Columns: location_code, location_name, period, _d, hbs.expenditure_by_group, hbs.expenditure_gross, hbs.expenditure_net
Rows: 23040
Location codes: 00, 01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, IR (IR is the Iran aggregate)
Count of raw rows by Jalali year: [('1394', 2304), ('1395', 2304), ('1396', 2304), ('1397', 2304), ('1398', 2304), ('1399', 2304), ('1400', 2304), ('1401', 2304), ('1402', 2304), ('1403', 2304)]

Columns below count distinct **province** codes with a non-null relevant value; IR is excluded.
Year | Urban food | Urban total | Rural food | Rural total | Matched provinces with exactly one of each
1394 | 31 | 31 | 31 | 31 | 31
1395 | 31 | 31 | 31 | 31 | 31
1396 | 31 | 31 | 31 | 31 | 31
1397 | 31 | 31 | 31 | 31 | 31
1398 | 31 | 31 | 31 | 31 | 31
1399 | 31 | 31 | 31 | 31 | 31
1400 | 31 | 31 | 31 | 31 | 31
1401 | 31 | 31 | 31 | 31 | 31
1402 | 31 | 31 | 31 | 31 | 31
1403 | 31 | 31 | 31 | 31 | 31

Source row examples (Markazi, 1394 only; values exclude any personal records):
('00', 'مرکزی', '1394', '{"محل سکونت": "روستایی", "سطح": "بخش COICOP", "گروه هزینه": "خوراکی و آشامیدنی غیرالکلی"}', 56140594.92881439, None, None)
('00', 'مرکزی', '1394', '{"محل سکونت": "روستایی", "سطح": "زیرگروه خوراکی", "گروه هزینه": "گوشت"}', 14091334.45818992, None, None)
('00', 'مرکزی', '1394', '{"محل سکونت": "روستایی"}', None, 152355422.36033863, 150074828.99891856)
('00', 'مرکزی', '1394', '{"محل سکونت": "شهری", "سطح": "بخش COICOP", "گروه هزینه": "خوراکی و آشامیدنی غیرالکلی"}', 54360491.600345165, None, None)
('00', 'مرکزی', '1394', '{"محل سکونت": "شهری", "سطح": "زیرگروه خوراکی", "گروه هزینه": "گوشت"}', 12331401.227722207, None, None)
('00', 'مرکزی', '1394', '{"محل سکونت": "شهری"}', None, 207793443.03327116, 205046224.12231025)
