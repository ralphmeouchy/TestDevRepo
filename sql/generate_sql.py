import os
import sys
import glob
import xml.etree.ElementTree as ET
from datetime import datetime

XML_DIR = os.path.join(os.path.dirname(__file__), "..", "xml")
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "sql_out")

def ensure_out():
    os.makedirs(OUT_DIR, exist_ok=True)

def sanitize(val: str) -> str:
    # minimal sanitization for demo purposes
    if val is None:
        return None
    return val.replace("'", "''").strip()

def customer_to_sql(cust_elem) -> str:
    # BUG: assumes id is an attribute on <customer>, but XML provides <id> sub-element
    cust_id = sanitize(cust_elem.get("id"))  # <-- BUG HERE
    name_elem = cust_elem.find("name")
    email_elem = cust_elem.find("email")

    name = sanitize(name_elem.text if name_elem is not None else None)
    email = sanitize(email_elem.text if email_elem is not None else None)

    # This will fail when cust_id is None (trying to format None or apply constraints)
    if not cust_id:
        raise ValueError("Missing required customer id attribute")

    cols = []
    vals = []
    for col, v in [("id", cust_id), ("name", name), ("email", email)]:
        if v is None:
            cols.append(col)
            vals.append("NULL")
        else:
            cols.append(col)
            vals.append(f"'{v}'")

    return f"INSERT INTO customers ({', '.join(cols)}) VALUES ({', '.join(vals)});"

def process_file(path: str) -> list[str]:
    tree = ET.parse(path)
    root = tree.getroot()
    sqls = []
    for cust in root.findall("customer"):
        sqls.append(customer_to_sql(cust))
    return sqls

def main():
    ensure_out()
    xml_files = sorted(glob.glob(os.path.join(XML_DIR, "*.xml")))
    if not xml_files:
        print("[INFO] No XML files found", file=sys.stderr)
        sys.exit(0)

    failure = False
    for xf in xml_files:
        base = os.path.basename(xf)
        out_path = os.path.join(OUT_DIR, base.replace(".xml", ".sql"))
        print(f"[{datetime.utcnow().isoformat()}Z] Transforming {base} -> {os.path.basename(out_path)}")
        try:
            statements = process_file(xf)
            with open(out_path, "w", encoding="utf-8") as f:
                f.write("-- generated SQL\n")
                for s in statements:
                    f.write(s + "\n")
        except ET.ParseError as e:
            failure = True
            print(f"[ERROR] XML parse failed for {base}: {e}", file=sys.stderr)
        except Exception as e:
            failure = True
            print(f"[ERROR] Transform failed for {base}: {e}", file=sys.stderr)

    if failure:
        sys.exit(1)
    print("[INFO] All transforms completed successfully")

if __name__ == "__main__":
    main()
