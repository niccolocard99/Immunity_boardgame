import csv

file_path = "Immunity_immune_cards_V2.csv"

with open(file_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()
    start_line = 0
    for i, line in enumerate(lines):
        if "Card Name" in line:
            start_line = i
            break
    
    print(f"Header found at line {start_line}")
    print(f"Header line: {lines[start_line]}")
    
    reader = csv.DictReader(lines[start_line:])
    print(f"Fieldnames: {reader.fieldnames}")
    
    for row in reader:
        print(f"First row keys: {list(row.keys())}")
        try:
            print(f"Name: {row['Card Name']}")
        except KeyError as e:
            print(f"KeyError: {e}")
        break
