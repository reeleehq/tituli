"""Blocks are placed, fitted and framed by what they really measure.

A part of a stack is as tall as the lines it wrapped to, a text fits only when
its widest line does, and a film is as wide as it is shown.
"""

import shutil
import subprocess
import time

import pytest
from PIL import Image

from tituli import Frame, TimedOverlay, caption, lower_third, note, title_card
from tituli.compose import MIN_LEGIBLE_SIZE, TextDoesNotFit, fit, truncate
from tituli.layout import measure
from tituli.style import CAPTION, TextStyle

FRAME = Frame.blank((1080, 1920), color="#000")
URL = "https://example.org/collections/photographs/1971/" + "park-" * 8 + "001"


def _rows(layout, size):
    """Baselines of the runs set at ``size`` pixels, top to bottom."""
    return sorted({round(r.y, 3) for r in layout.runs if r.face.size == size})


# --- the height of a stacked part ---------------------------------------------


@pytest.mark.parametrize("anchor", ["center", "top-left"])
def test_a_subtitle_starts_below_the_last_line_of_a_wrapped_title(anchor):
    lay = title_card(
        "A title long enough to need several lines on a portrait frame",
        "the subtitle",
        kicker="part one",
        frame=FRAME,
        anchor=anchor,
    )
    title = max(r.face.size for r in lay.runs)
    rows = _rows(lay, title)
    assert len(rows) > 1  # the premise: the title wrapped
    line_height = rows[1] - rows[0]
    subtitle = [r for r in lay.runs if r.y > rows[-1]]
    assert "".join(r.text for r in subtitle).replace(" ", "") == "thesubtitle"
    assert min(r.y - r.face.ascent for r in subtitle) >= rows[-1]
    assert min(r.y for r in subtitle) - rows[-1] < 2 * line_height


def test_the_gap_under_a_title_does_not_depend_on_how_its_lines_were_broken():
    """Wrapped here or broken by the caller, the same lines take the same height."""
    style = TextStyle(size=0.03)
    kwargs = dict(frame=FRAME, title_style=style)
    wrapped = title_card("word " * 30, "sub", **kwargs)
    rows = _rows(wrapped, style.px(FRAME.height))
    lines = [" ".join(r.text for r in wrapped.runs if round(r.y, 3) == y) for y in rows]
    assert len(lines) > 1
    broken = title_card("\n".join(lines), "sub", **kwargs)
    assert [(r.text, round(r.y, 3)) for r in broken.runs] == [
        (r.text, round(r.y, 3)) for r in wrapped.runs
    ]


# --- the width of the widest line ---------------------------------------------


def test_a_single_wide_word_is_shrunk_to_the_width():
    style = TextStyle(size=0.05)
    body, used = fit("Donaudampfschiff", style, 1920.0, max_width=500, max_lines=2)
    assert body == "Donaudampfschiff"
    assert MIN_LEGIBLE_SIZE <= used.size < style.size
    assert measure(body, used, 1920.0) <= 500


def test_a_word_too_wide_at_the_smallest_size_is_refused():
    with pytest.raises(TextDoesNotFit) as exc:
        fit(URL, TextStyle(size=0.05), 1920.0, max_width=400, max_lines=3)
    e = exc.value
    assert e.lines_at_min == 1 and e.max_lines == 3
    assert "wider than" in str(e) and "still needs" not in str(e)
    assert "more lines" not in str(e)  # they would not help
    assert "break in it" in str(e)


@pytest.mark.parametrize(
    "build",
    [
        lambda text: caption(text, frame=FRAME),
        lambda text: caption("Short", text, frame=FRAME),
        lambda text: lower_third(text, frame=FRAME),
    ],
)
def test_builders_keep_a_long_word_inside_the_safe_area_or_refuse(build):
    box = build("photographs/1971/01").bbox()
    assert box.x0 >= FRAME.safe.x0 - 0.5 and box.x1 <= FRAME.safe.x1 + 0.5
    with pytest.raises(TextDoesNotFit):
        build(URL * 2)


def _type_size(lay):
    """The size of the first run, as a fraction of the frame's height."""
    return round(lay.runs[0].face.size / FRAME.height, 3)


def _text(lay):
    """What is drawn (a letter-spaced style has one run per character)."""
    return "".join(r.text for r in lay.runs)


@pytest.mark.parametrize("on_overflow", ["fit", "truncate"])
@pytest.mark.parametrize(
    "credit", ["https://example.org/photos/1971", "The Harbour Archive, box 12"]
)
def test_a_credit_too_wide_for_its_column_is_whole_while_it_is_safe(
    credit, on_overflow
):
    credit = credit.replace(" ", "\u00a0")
    lay = caption("Harbour, 1971", credit, frame=FRAME, on_overflow=on_overflow)
    assert _text(lay) == "Harbour, 1971" + credit
    assert lay.bbox().x1 <= FRAME.safe.x1


@pytest.mark.parametrize("anchor", ["bottom-left", "bottom", "bottom-right"])
def test_a_word_wider_than_the_safe_area_is_refused_or_cut(anchor):
    word, size = "https://example.org/", CAPTION.size
    while measure(word, CAPTION, FRAME.height) <= FRAME.safe.width:
        word += "p"
    assert measure(word, CAPTION, FRAME.height) < FRAME.width  # inside the frame
    style = CAPTION.with_(size=size)
    kwargs = dict(frame=FRAME, anchor=anchor, max_lines=1, style=style)
    whole = caption(word[:-1], **kwargs)
    assert _text(whole) == word[:-1] and _type_size(whole) == size
    assert FRAME.safe.x0 - 1 <= whole.bbox().x0
    assert whole.bbox().x1 <= FRAME.safe.x1 + 1
    assert _type_size(caption(word, **kwargs)) < size
    cut = caption(word, on_overflow="truncate", **kwargs)
    assert _text(cut).endswith("…") and cut.bbox().x1 <= FRAME.safe.x1 + 1


def test_a_licence_blob_keeps_its_url_whole():
    url = "https://creativecommons.org/licenses/by-sa/4.0"
    blob = f"{url} licensed for reuse with attribution, see the page for the terms " * 2
    lay = caption("Harbour", blob, frame=FRAME, on_overflow="truncate")
    assert _text(lay).startswith(f"Harbour{url}") and _text(lay).endswith("…")
    assert lay.bbox().x1 <= FRAME.safe.x1


def test_a_long_word_is_cut_in_a_moment():
    started = time.perf_counter()
    cut = truncate("abcdefghij" * 2000, CAPTION, 1920, max_width=534, max_lines=2)
    assert cut.endswith("…") and time.perf_counter() - started < 5


def test_empty_text_can_be_measured_by_every_engine():
    pytest.importorskip("uharfbuzz")
    pytest.importorskip("freetype")
    from tituli.shaping import HarfBuzzEngine

    engine = HarfBuzzEngine()
    lay = lower_third("", "the role", frame=FRAME, engine=engine)
    assert _text(lay) == "the role"
    lay = note(["one", "", "two"], frame=FRAME, engine=engine)
    assert _text(lay) == "onetwo"
    lay = caption("One\n\nTwo", frame=FRAME, engine=engine)
    assert _text(lay) == "OneTwo"


@pytest.mark.parametrize("text", [URL * 2, f"see {URL * 2} for terms", f"{URL * 2} a"])
@pytest.mark.parametrize("max_lines", [1, 3])
def test_truncated_lines_all_fit(text, max_lines):
    out = truncate(text, CAPTION, 1920, max_width=600, max_lines=max_lines)
    lines = out.split("\n")
    assert len(lines) <= max_lines and "…" in out
    assert all(measure(l, CAPTION, 1920) <= 600 for l in lines)


# --- the size of a film as it is shown -----------------------------------------


@pytest.fixture
def turned_clip(tmp_path):
    """Makes a clip stored 128x72 that is shown turned by ``degrees``."""
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        pytest.skip("ffmpeg not on PATH")
    from tituli import video

    def make(degrees):
        flat = video.still(
            Image.new("RGB", (128, 72), (30, 60, 90)),
            tmp_path / "flat.mp4",
            duration=0.4,
            fps=10,
        )
        out = tmp_path / f"turned{degrees}.mp4"
        done = subprocess.run(
            [video.ffmpeg_path(), "-y", "-loglevel", "error"]
            + ["-display_rotation", str(degrees), "-i", str(flat)]
            + ["-c", "copy", str(out)],
            capture_output=True,
            text=True,
        )
        if done.returncode:  # -display_rotation came with ffmpeg 6
            pytest.skip(f"this ffmpeg cannot mark a rotation: {done.stderr[-200:]}")
        return out

    return make


@pytest.mark.parametrize(
    "degrees, shown",
    [(0, (128, 72)), (90, (72, 128)), (-90, (72, 128)), (180, (128, 72))],
)
def test_probe_size_is_the_size_as_shown(turned_clip, degrees, shown):
    from tituli import video

    assert video.probe_size(turned_clip(degrees)) == shown


def test_probe_size_names_a_file_without_a_picture(tmp_path):
    from tituli import video

    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        pytest.skip("ffmpeg not on PATH")
    sound = tmp_path / "sound.wav"
    subprocess.run(
        [video.ffmpeg_path(), "-y", "-loglevel", "error", "-f", "lavfi"]
        + ["-i", "sine=d=0.1", str(sound)],
        check=True,
    )
    with pytest.raises(ValueError, match="sound.wav"):
        video.probe_size(sound)


def test_overlay_on_a_turned_film_covers_the_frame_as_shown(turned_clip, tmp_path):
    from tituli import video

    card = Image.new("RGB", (72, 128), (255, 0, 0))
    out = video.overlay(
        turned_clip(90),
        [TimedOverlay(None, 0, 0.4, image=card, fade_in=0, fade_out=0)],
        tmp_path / "out.mp4",
    )
    assert video.probe_size(out) == (72, 128)
    still = tmp_path / "frame.png"
    subprocess.run(
        [video.ffmpeg_path(), "-y", "-loglevel", "error", "-i", str(out)]
        + ["-frames:v", "1", str(still)],
        check=True,
    )
    img = Image.open(still).convert("RGB")
    assert img.size == (72, 128)
    corners = [img.getpixel(p) for p in [(2, 2), (69, 2), (2, 125), (69, 125)]]
    assert all(r > 200 and g < 60 and b < 60 for r, g, b in corners)
