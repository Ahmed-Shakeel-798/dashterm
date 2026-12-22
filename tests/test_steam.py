from pathlib import Path

from dashterm.launcher.steam import list_steam_games, parse_library_paths, parse_manifest

VDF = '''"libraryfolders"
{
    "0" { "path" "C:\\\\Program Files (x86)\\\\Steam" }
    "1" { "path" "D:\\\\Games\\\\SteamLibrary" }
}'''


def manifest(appid, name):
    return f'"AppState"\n{{\n\t"appid"\t\t"{appid}"\n\t"name"\t\t"{name}"\n}}'


def test_parse_library_paths():
    paths = parse_library_paths(VDF)
    assert [str(p) for p in paths] == [r"C:\Program Files (x86)\Steam", r"D:\Games\SteamLibrary"]


def test_parse_manifest():
    entry = parse_manifest(manifest("730", "Counter-Strike 2"))
    assert entry.name == "Counter-Strike 2"
    assert entry.target == "steam://rungameid/730"
    assert entry.kind == "steam"


def test_parse_manifest_ignores_redistributables_and_junk():
    assert parse_manifest(manifest("228980", "Steamworks Common Redistributables")) is None
    assert parse_manifest("garbage") is None


def test_list_steam_games_reads_all_libraries(tmp_path: Path):
    root, extra = tmp_path / "Steam", tmp_path / "Library"
    for lib in (root, extra):
        (lib / "steamapps").mkdir(parents=True)
    (root / "steamapps" / "libraryfolders.vdf").write_text(f'"path" "{str(extra)}"')
    (root / "steamapps" / "appmanifest_1.acf").write_text(manifest("1", "Zeta"))
    (extra / "steamapps" / "appmanifest_2.acf").write_text(manifest("2", "Alpha"))
    (extra / "steamapps" / "appmanifest_228980.acf").write_text(manifest("228980", "Redist"))
    assert [g.name for g in list_steam_games(root)] == ["Alpha", "Zeta"]


def test_list_steam_games_without_steam(monkeypatch):
    monkeypatch.setattr("dashterm.launcher.steam.find_steam_root", lambda: None)
    assert list_steam_games() == []
