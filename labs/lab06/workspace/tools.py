from pathlib import Path
WORKSPACE = Path(__file__).resolve().parent / "workspace"

def _get_path(path):
    if path.startswith("/") or ".." in Path(path).parts:
        return None, f"ERROR: path not allowed: {path}"
    return WORKSPACE / path, None

def read_file(path):
    file_path, error = _get_path(path)
    if error:
        return error
    if not file_path.is_file():
        return f"ERROR: no such file: {path}"
    try:
        return file_path.read_text()
    except OSError:
        return f"ERROR: could not read file: {path}"

def count_matching_lines(path, word):
    file_path, error = _get_path(path)
    if error:
        return error
    if not file_path.is_file():
        return f"ERROR: no such file: {path}"
    try:
        with file_path.open() as f:
            return sum(word in line for line in f)
    except OSError:
        return f"ERROR: could not read file: {path}"
def write_file(path, text):
    file_path, error = _get_path(path)
    if error:
        return error
    try:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(text)
        return f"wrote {len(text.encode())} bytes to {path}."
    except OSError:
        return f"ERROR: could not write file: {path}"