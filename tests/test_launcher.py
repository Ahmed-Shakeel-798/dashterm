import json

from dashterm.launcher.models import AppEntry
from dashterm.launcher.search import search
from dashterm.launcher.startmenu import list_start_apps, parse_start_apps

ENTRIES = [
    AppEntry("Docker Desktop", "x"),
    AppEntry("Steam", "y"),
    AppEntry("Google Chrome", "z"),
    AppEntry("Visual Studio Code", "w"),
]


def names(query):
    return [e.name for e in search(query, ENTRIES)]


def test_empty_query_returns_nothing():
    assert names("") == [] and names("   ") == []


def test_prefix_and_substring_matches():
    assert names("dock") == ["Docker Desktop"]
    assert names("chrome") == ["Google Chrome"]


def test_prefix_ranks_before_substring():
    entries = [AppEntry("Big Steam Thing", "a"), AppEntry("Steam", "b")]
    assert [e.name for e in search("steam", entries)] == ["Steam", "Big Steam Thing"]


def test_typo_still_matches():
    assert "Docker Desktop" in names("dokcer")


def test_no_match():
    assert names("zzzzqqq") == []


def test_parse_start_apps_list_and_dedupes():
    out = json.dumps([
        {"Name": "Steam", "AppID": "Steam"},
        {"Name": "steam", "AppID": "Other"},
        {"Name": "Docker Desktop", "AppID": "Docker.Desktop"},
        {"Name": "", "AppID": "bad"},
    ])
    entries = parse_start_apps(out)
    assert [e.name for e in entries] == ["Docker Desktop", "Steam"]
    assert entries[0].target == "shell:AppsFolder\\Docker.Desktop"


def test_parse_start_apps_single_object_and_empty():
    one = parse_start_apps(json.dumps({"Name": "Steam", "AppID": "Steam"}))
    assert [e.name for e in one] == ["Steam"]
    assert parse_start_apps("") == []


def test_list_start_apps_empty_off_windows(monkeypatch):
    monkeypatch.setattr("dashterm.launcher.startmenu.sys.platform", "linux")
    assert list_start_apps() == []


def test_loosely_similar_names_are_not_suggested():
    entries = [AppEntry("Docker Desktop", "x"), AppEntry("Dota 2", "y")]
    assert [e.name for e in search("dock", entries)] == ["Docker Desktop"]
