import re

BANNED_KEYWORDS = [
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE",
    "EXEC", "EXECUTE", "INTO", "TRUNCATE", "MERGE", "CALL",
    "GRANT", "REVOKE", "COMMIT", "ROLLBACK",
]
BANNED_PATTERN = re.compile(r"\b(" + "|".join(BANNED_KEYWORDS) + r")\b")

COMMENT_PATTERN = re.compile(r"--[^\n]*|/\*.*?\*/", re.DOTALL)
STRING_PATTERN = re.compile(r"'(?:[^']|'')*'")


def mask_code(sql):
    sql = COMMENT_PATTERN.sub(" ", sql)
    sql = STRING_PATTERN.sub("''", sql)
    return sql


def validate_sql(sql):
    sql = sql.replace("```sql", "").replace("```", "").strip()
    sql = sql.rstrip(";").strip()

    code = mask_code(sql)

    if not re.match(r"^SELECT\b", code, re.IGNORECASE):
        return False, "SQL query must start with SELECT.", None
    if BANNED_PATTERN.search(code.upper()):
        return False, "SQL query contains banned keywords.", None
    if ";" in code:
        return False, "SQL query must not contain semicolons.", None
    return True, "ok", sql