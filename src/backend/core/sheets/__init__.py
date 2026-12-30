"""Sort a clinic's recovery sheet into lines for a guide.

`blocks` reads the pasted text as paragraphs, headings and list items. `pieces` numbers their
parts and finds the words that introduce each one. The model only says which pieces make up a
line. `assembly` builds the lines from the sheet's own words.
"""
