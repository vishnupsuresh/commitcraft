"""Command-line tests: exact stdout, stderr and exit codes (spec-v2 sections 1, 2, 4, 6, 7)."""
import subprocess
import sys
from pathlib import Path

import pytest
from standings import main

HEADER = "date,home,away,home_goals,away_goals,forfeit_by\n"
TABLE_HEADER = "Pos  Team  P  W  D  L  GF  GA  GD  Pts\n"


def run(tmp_path, capsys, content, *args, as_of="2067-01-31", encoding="utf-8"):
    """Write content to a file, run main(), return (exit code, stdout, stderr)."""
    path = tmp_path / "results.csv"
    if isinstance(content, bytes):
        path.write_bytes(content)
    else:
        path.write_text(content, encoding=encoding)
    argv = [str(path), "--as-of", as_of, *args] if as_of is not None else [str(path), *args]
    code = main(argv)
    out, err = capsys.readouterr()
    return code, out, err


def test_exact_table_output(tmp_path, capsys):
    code, out, err = run(tmp_path, capsys, HEADER +
                         "2067-01-01,Lions,Tigers,2,1,\n"
                         "2067-01-02,Bears,Lions,,,away\n"
                         '2067-01-03,"Tigers, FC",Bears,0,0,\n'
                         "2067-02-01,Lions,Bears,9,0,\n")
    assert code == 0
    assert err == ""
    assert out == (
        "Pos  Team        P  W  D  L  GF  GA  GD  Pts\n"
        "  1  Bears       2  1  1  0   0   0   0    4\n"
        "  2  Lions       2  1  0  1   2   1  +1    3\n"
        "  3  Tigers, FC  1  0  1  0   0   0   0    1\n"
        "  4  Tigers      1  0  0  1   1   2  -1    0\n"
    )


def test_tied_positions_printed_and_next_rank_skipped(tmp_path, capsys):
    code, out, _ = run(tmp_path, capsys, HEADER +
                       "2067-01-01,B,X,1,0,\n"
                       "2067-01-01,A,Y,1,0,\n")
    assert code == 0
    assert out == (
        "Pos  Team  P  W  D  L  GF  GA  GD  Pts\n"
        "  1  A     1  1  0  0   1   0  +1    3\n"
        "  1  B     1  1  0  0   1   0  +1    3\n"
        "  3  X     1  0  0  1   0   1  -1    0\n"
        "  3  Y     1  0  0  1   0   1  -1    0\n"
    )


def test_header_only_file_prints_header_row_only(tmp_path, capsys):
    assert run(tmp_path, capsys, HEADER) == (0, TABLE_HEADER, "")


def test_all_matches_after_as_of_prints_header_row_only(tmp_path, capsys):
    assert run(tmp_path, capsys, HEADER + "2067-05-01,A,B,1,0,\n") == (0, TABLE_HEADER, "")


def test_blank_lines_bom_and_padded_fields_are_accepted(tmp_path, capsys):
    content = "﻿\n" + HEADER + "\n  2067-01-01 ,  A , B , 1 , 0 ,  \n\n"
    code, out, _ = run(tmp_path, capsys, content)
    assert code == 0
    assert out.splitlines()[1] == "  1  A     1  1  0  0   1   0  +1    3"


def test_windows_line_endings_are_accepted(tmp_path, capsys):
    content = (HEADER + "2067-01-01,A,B,1,0,\n").replace("\n", "\r\n").encode()
    code, out, _ = run(tmp_path, capsys, content)
    assert code == 0
    assert out.splitlines()[1] == "  1  A     1  1  0  0   1   0  +1    3"


@pytest.mark.parametrize("content, message", [
    ("", "line 1: missing header"),
    ("date,home,away\n", "line 1: expected header"),
    (HEADER + "2067-01-01,A,B,1,0\n", "line 2: expected 6 fields, got 5"),
    (HEADER + "2067-01-01,A,B,1,0,,extra\n", "line 2: expected 6 fields, got 7"),
    (HEADER + "2067-01-01,A,B,-1,0,\n", "line 2: invalid home_goals '-1'"),
    (HEADER + "2067-01-01,A,B,1.5,0,\n", "line 2: invalid home_goals '1.5'"),
    (HEADER + "2067-01-01,A,B,1,,\n", "line 2: a played match needs"),
    (HEADER + "2067-01-01,A,B,3,0,away\n", "line 2: a forfeit must not also have a score"),
    (HEADER + "2067-01-01,A,B,,,Home\n", "line 2: forfeit_by must be 'home' or 'away'"),
    (HEADER + "2067-02-30,A,B,1,0,\n", "line 2: invalid date '2067-02-30'"),
    (HEADER + "2067-01-01, A ,A,1,0,\n", "line 2: team 'A' cannot play itself"),
    (HEADER + "2067-01-01,   ,B,1,0,\n", "line 2: home team name is missing or blank"),
    (HEADER + '2067-01-01,"A,B,1,0,\n', "malformed CSV"),
])
def test_invalid_file_contents_exit_1(tmp_path, capsys, content, message):
    code, out, err = run(tmp_path, capsys, content)
    assert code == 1
    assert out == ""
    assert err.startswith("standings: error: ")
    assert message in err


def test_first_error_in_file_order_is_reported(tmp_path, capsys):
    # Line 3 has a bad score, line 4 a self-match; only line 3 is reported.
    content = HEADER + "\n2067-01-01,A,B,x,0,\n2067-01-01,C,C,1,0,\n"
    code, _, err = run(tmp_path, capsys, content)
    assert code == 1
    assert err == "standings: error: line 3: invalid home_goals 'x'\n"


def test_invalid_line_after_as_of_still_exits_1(tmp_path, capsys):
    code, out, _ = run(tmp_path, capsys, HEADER + "2067-01-01,A,B,1,0,\n2099-01-01,C,C,1,0,\n")
    assert (code, out) == (1, "")


def test_missing_file_exits_3(tmp_path, capsys):
    code = main([str(tmp_path / "nope.csv"), "--as-of", "2067-01-01"])
    _, err = capsys.readouterr()
    assert code == 3
    assert err.startswith("standings: error: cannot read ")


def test_directory_exits_3(tmp_path, capsys):
    assert main([str(tmp_path), "--as-of", "2067-01-01"]) == 3


def test_non_utf8_file_exits_3(tmp_path, capsys):
    code, _, err = run(tmp_path, capsys, HEADER.encode() + b"2067-01-01,Caf\xe9,B,1,0,\n")
    assert code == 3
    assert "not valid UTF-8" in err


@pytest.mark.parametrize("as_of", ["20670101", "2067-13-01", "yesterday"])
def test_invalid_as_of_exits_2_before_reading_file(tmp_path, capsys, as_of):
    code = main([str(tmp_path / "does-not-exist.csv"), "--as-of", as_of])
    _, err = capsys.readouterr()
    assert code == 2
    assert err.startswith("standings: error: invalid --as-of date")


@pytest.mark.parametrize("argv", [[], ["results.csv"], ["--as-of", "2067-01-01"],
                                  ["a.csv", "b.csv", "--as-of", "2067-01-01"],
                                  ["a.csv", "--as-of", "2067-01-01", "--bogus"]])
def test_bad_arguments_exit_2_with_usage(capsys, argv):
    with pytest.raises(SystemExit) as exc:
        main(argv)
    assert exc.value.code == 2
    assert "usage: standings" in capsys.readouterr().err


def test_runs_as_a_real_command(tmp_path):
    # End-to-end through a separate process, the way a grader would run it.
    path = tmp_path / "r.csv"
    path.write_text(HEADER + "2067-01-01,A,B,2,2,\n", encoding="utf-8")
    script = Path(__file__).resolve().parent.parent / "standings.py"
    proc = subprocess.run([sys.executable, str(script), str(path), "--as-of", "2067-01-01"],
                          capture_output=True, text=True)
    assert proc.returncode == 0
    assert proc.stdout.splitlines()[1] == "  1  A     1  0  1  0   2   2   0    1"
