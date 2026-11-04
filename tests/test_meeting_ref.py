"""
A Parser test for the main parser.  
"""

import pytest

from app.ingestion.meeting_ref import (
    InvalidPath,
    WrongHostName,
    WrongScheme,
    meeting_id_parser,
)


def test_meeting_parser(): 
    assert meeting_id_parser("https://meet.google.com/abc-defg-hij") == "abc-defg-hij"


# ── Normal Links Testing ───────────────────────────────────────────────────────────── 
@pytest.mark.parametrize(
    "urls, expected",
    [
        ("https://meet.google.com/abc-defg-hij","abc-defg-hij"),
        ("https://meet.google.com/abc-defg-hij?authuser=0", "abc-defg-hij"),
        ("https://meet.google.com/abc-defg-hij/transcribe", "abc-defg-hij"),
        ("https://meet.google.com/abc-defg-hij/..", "abc-defg-hij"),
        ("https://meet.google.com//abc-defg-hij", "abc-defg-hij"),
        ("abc-defg-hij", "abc-defg-hij"),
        ("ABC-DEFG-HIJ", "abc-defg-hij"),
        (" https://meet.google.com/abc-defg-hij ", "abc-defg-hij"),
        ("https://MEET.GOOGLE.COM/ABC-DEFG-HIJ", "abc-defg-hij"),
        ("abc-defg-hij\n", "abc-defg-hij"),
        ("https://meet.google.com/abc-defg-hij ", "abc-defg-hij"),
        ],
    ids=[
        "Normal", "Query_Fragment", "Extra_Segment",
        "Traversal", "Double_Slashes", "Bare_Id",
        "Upper_Case", "Sorrunding_Spaces", "Upper_Case_Host",
        "Following_Space", "Url_Trailing_Space"
        ]
    
)
def test_valid(urls, expected):
    assert meeting_id_parser(urls) == expected


# ── Wrong Scheme Testing ───────────────────────────────────────────────────────────── 
@pytest.mark.parametrize(
    "urls",
    [
        "http://evil.com/abc-defg-hij",
        "fhtp://meet.google.com.evil.com/abc-defg-hij",
        "javascript:abc-defg-hij",
    ]
)
def test_reject_scheme(urls):
    with pytest.raises(WrongScheme):
        meeting_id_parser(urls)


# ── Wrong Host Testing ───────────────────────────────────────────────────────────── 
@pytest.mark.parametrize(
    "urls",
    [
        "https://evil.com/abc-defg-hij",
        "https://meet.google.com.evil.com/abc-defg-hij",
        "https://meet.google.com@evil.com/abc-defg-hij",
        "https://evil.com/meet.google.com/abc-defg-hij",
        "https://meet.google.com:443/abc-defg-hij",
    ]
)
def test_reject_hostname(urls):
    with pytest.raises(WrongHostName):
        meeting_id_parser(urls)

# ── Invalid Testing ───────────────────────────────────────────────────────────── 
@pytest.mark.parametrize(
    "urls",
    [
        "https://meet.google.com/abc-defg",
        "https://meet.google.com/abc-defg-hijk",
        "https://meet.google.com/xabc-defg-hij",
        "https://meet.google.com/foo/abc-defg-hij",
        "https://meet.google.com/abc-defg-hij'; DROP TABLE meetings;--	injection",
        "https://meet.google.com/",
        "https://meet.google.com",
        "..",
        " ",
        "abc-defg-hij\x00",
        "abc-d\nefg-hij", 
        "https://meet.google.com/abc-defg-hi%6a", 
        "meet.google.com/abc-defg-hij",
        "https://meet.google.com/abc-d\nefg-hij",
        "http://[",
        "https://meet.google.com/ abc-defg-hij",
        "https://meet.google.com/abc-defg-hij /x",
        "https://meet.google.com/abc-defg-hij ?x=1",
    ]
)
def test_reject_path(urls):
    with pytest.raises(InvalidPath):
        meeting_id_parser(urls)
