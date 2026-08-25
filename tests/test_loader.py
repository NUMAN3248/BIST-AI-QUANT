import pytest

from bist_ai_quant.data.loader import CSVSource


def test_csv_source_loads_and_sorts(tmp_path):
    csv_content = (
        "date,open,high,low,close,volume\n"
        "2024-01-03,10,11,9,10.5,1000\n"
        "2024-01-02,9,10,8,9.5,900\n"
    )
    p = tmp_path / "data.csv"
    p.write_text(csv_content, encoding="utf-8")

    source = CSVSource(p)
    series = source.load("TEST")

    assert len(series) == 2
    assert series.bars[0].dt.isoformat() == "2024-01-02"
    assert series.bars[1].dt.isoformat() == "2024-01-03"


def test_csv_source_missing_file_raises(tmp_path):
    source = CSVSource(tmp_path / "yok.csv")
    with pytest.raises(FileNotFoundError):
        source.load("TEST")


def test_csv_source_missing_column_raises(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text("date,open,high,low,close\n2024-01-02,10,11,9,10.5\n", encoding="utf-8")
    source = CSVSource(p)
    with pytest.raises(ValueError):
        source.load("TEST")


def test_example_sample_csv_loads(tmp_path, request):
    # examples/sample_parsan.csv projeyle birlikte gelir ve gerçekten yüklenebilmelidir.
    repo_root = request.config.rootpath
    sample = repo_root / "examples" / "sample_parsan.csv"
    if not sample.exists():
        pytest.skip("examples/sample_parsan.csv bulunamadı")
    source = CSVSource(sample)
    series = source.load("PARSAN")
    assert len(series) > 100
