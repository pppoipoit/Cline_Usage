from conftest import make_items

from cline_usage import records, store


def test_roundtrip(tmp_path):
    rows = [records.csv_row(i) for i in make_items(20)]
    path = tmp_path / "rows.csv"
    store.save_csv(rows, path)
    loaded = store.load_cache(path)
    assert len(loaded) == 20
    assert [records.row_key(r) for r in loaded] == [records.row_key(r) for r in rows]


def test_load_skips_truncated_last_line(tmp_path):
    path = tmp_path / "rows.csv"
    path.write_text("createdAt,model,provider,promptTokens,completionTokens,totalTokens,cachedTokens,creditsUsed,costUsd\n"
                    "2026-09-28T13:14:52.6662Z,m,p,1,1,2,0,0,5\n"
                    "2026-08-19T10:33:19", encoding="utf-8")
    assert len(store.load_cache(path)) == 1


def test_missing_file_gives_empty_list(tmp_path):
    assert store.load_cache(tmp_path / "nope.csv") == []


def test_sort_rows_orders_by_time_not_by_string():
    # ตามสตริง ".6662Z" > ".51969Z" แต่ตามเวลา .51969 (=0.51969s) เร็วกว่า .6662 (=0.6662s)
    a = {"createdAt": "2026-01-01T00:00:00.6662Z"}
    b = {"createdAt": "2026-01-01T00:00:00.51969Z"}
    assert store.sort_rows([b, a]) == [a, b]
