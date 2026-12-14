"""Per-style default background assembly tests.

Covers services/styles.py (_DEFAULT_BG attachment), services/backgrounds.py
(build_background_clause's new 4th default_bg arg) and services/ai.py
(build_sprite_prompt passing st.get('default_bg') through).
"""
import os
import sys
import pytest

sys.path.insert(0, "/app/backend")

from services.styles import STYLES, resolve_style  # noqa: E402
from services.backgrounds import build_background_clause, validate_background  # noqa: E402
from services.ai import build_sprite_prompt  # noqa: E402

PRESET_STYLES = (
    "pixel_art", "watercolour", "comic_ink", "oil_painting", "synthwave",
    "pencil_sketch", "papercraft", "low_poly", "pop_art", "blueprint",
)

EXPECTED_DEFAULT_BG = {
    "pixel_art": ("#78C3E8", "Sky blue", "sky-blue"),
    "watercolour": ("#F5F1EA", "Cold-press paper", "cold-press"),
    "comic_ink": ("#F7F3E8", "Halftone white", "halftone"),
    "oil_painting": ("#D7D0C4", "Canvas taupe", "canvas"),
    "synthwave": ("#2B0C54", "Synth night", "synthwave"),
    "pencil_sketch": ("#F3F1EC", "Sketch paper", "sketch paper"),
    "papercraft": ("#EFE7D6", "Cut-paper cream", "cut-paper"),
    "low_poly": ("#DBE3EC", "Faceted mist", "low-poly"),
    "pop_art": ("#FFD400", "Pop yellow", "pop-art yellow"),
    "blueprint": ("#0D2A6B", "Blueprint blue", "blueprint-blue"),
}


class TestStyleDefaultBg:
    """styles.resolve_style(sid)['default_bg'] should exist for 10 presets, not custom."""

    @pytest.mark.parametrize("sid", PRESET_STYLES)
    def test_preset_has_default_bg(self, sid):
        st = resolve_style(sid)
        assert "default_bg" in st, f"{sid} missing default_bg"
        dbg = st["default_bg"]
        swatch, label, needle = EXPECTED_DEFAULT_BG[sid]
        assert dbg["swatch"] == swatch
        assert dbg["label"] == label
        assert isinstance(dbg["clause"], str) and dbg["clause"]
        assert needle.lower() in dbg["clause"].lower(), (
            f"{sid}: expected '{needle}' in clause '{dbg['clause']}'"
        )

    def test_custom_has_no_default_bg(self):
        assert "default_bg" not in STYLES["custom"]


class TestBuildBackgroundClauseDefault:
    """build_background_clause default branch uses style default_bg if provided."""

    @pytest.mark.parametrize("sid", PRESET_STYLES)
    def test_default_uses_style_clause(self, sid):
        st = resolve_style(sid)
        dbg = st["default_bg"]
        framing, clause = build_background_clause(
            "car", {"mode": "default"}, st["bg_style"], dbg
        )
        # Must mention the style's flat backdrop clause, NOT neutral light-grey.
        assert dbg["clause"] in clause
        assert "neutral light-grey" not in clause
        assert "NOT a real-world scene" in clause  # anti-scene guard preserved
        assert "car" in framing

    def test_default_without_default_bg_is_neutral_grey(self):
        framing, clause = build_background_clause("car", {"mode": "default"}, "cel-shaded pixel-art")
        assert "neutral light-grey" in clause
        assert framing

    def test_custom_style_default_is_neutral_grey(self):
        st = resolve_style("custom")
        framing, clause = build_background_clause(
            "car", {"mode": "default"}, st["bg_style"], st.get("default_bg")
        )
        assert "neutral light-grey" in clause

    def test_three_arg_backcompat(self):
        # Legacy callers without the 4th arg still work (no default_bg => grey).
        framing, clause = build_background_clause("car", {"mode": "default"}, "cel-shaded pixel-art")
        assert "neutral light-grey" in clause


class TestBuildBackgroundClauseNonDefaultUnchanged:
    """default_bg must not affect other modes."""

    def _call(self, bg):
        dbg = resolve_style("blueprint")["default_bg"]
        a = build_background_clause("car", bg, "blueprint", dbg)
        b = build_background_clause("car", bg, "blueprint")
        return a, b

    def test_color_unchanged(self):
        a, b = self._call({"mode": "color", "color": "#FF0000"})
        assert a == b
        assert "#FF0000" in a[1]

    def test_gradient_unchanged(self):
        a, b = self._call({"mode": "gradient", "color_top": "#000000", "color_bottom": "#FFFFFF"})
        assert a == b

    def test_scene_unchanged(self):
        a, b = self._call({"mode": "scene", "setting": "coastal_road", "vibe": "golden_hour"})
        assert a == b

    def test_pattern_unchanged(self):
        a, b = self._call({"mode": "pattern", "pattern": "carbon_fiber"})
        assert a == b

    def test_custom_unchanged(self):
        a, b = self._call({"mode": "custom", "prompt": "a sunset"})
        assert a == b

    def test_photo_unchanged(self):
        a, b = self._call({"mode": "photo"})
        assert a == b

    def test_ref_scene_handled_in_ai_layer(self):
        # build_background_clause has no explicit ref_scene branch — ai.py
        # (build_sprite_prompt) overrides the clause. Verify the end-to-end
        # prompt replaces the default/style clause with the ref_scene one.
        car = {"vehicle_type": "Car", "make": "Honda", "model": "Civic"}
        prompt, _ = build_sprite_prompt(
            car, {"mode": "ref_scene"}, style="blueprint",
            has_style_ref=True, style_ref_desc="watercolour wash",
            ref_scene_desc="a city street",
        )
        assert "city street" in prompt
        # Must NOT inject blueprint default clause when ref_scene is active
        assert "flat blueprint-blue field" not in prompt


class TestValidateBackgroundUnchanged:
    """validate_background behaviour must be unaffected."""

    def test_default(self):
        assert validate_background({"mode": "default"}) == {"mode": "default"}

    def test_color(self):
        v = validate_background({"mode": "color", "color": "#aabbcc"})
        assert v == {"mode": "color", "color": "#AABBCC"}

    def test_scene_requires_something(self):
        with pytest.raises(ValueError):
            validate_background({"mode": "scene"})

    def test_invalid_mode(self):
        with pytest.raises(ValueError):
            validate_background({"mode": "nope"})


class TestBuildSpritePromptIntegration:
    """ai.build_sprite_prompt must inject the style-specific default clause."""

    CAR = {"vehicle_type": "Car", "year": "2020", "color": "red",
           "make": "Honda", "model": "Civic", "photo_description": "a red civic"}

    @pytest.mark.parametrize("sid", PRESET_STYLES)
    def test_default_bg_prompt_has_style_clause(self, sid):
        prompt, _ = build_sprite_prompt(self.CAR, {"mode": "default"}, style=sid)
        dbg = STYLES[sid]["default_bg"]
        assert dbg["clause"] in prompt, f"{sid}: style clause missing from prompt"
        assert "neutral light-grey" not in prompt

    def test_blueprint_mentions_drafting_grid(self):
        prompt, _ = build_sprite_prompt(self.CAR, {"mode": "default"}, style="blueprint")
        low = prompt.lower()
        assert "blueprint-blue" in low
        assert "drafting grid" in low

    def test_pop_art_mentions_halftone(self):
        prompt, _ = build_sprite_prompt(self.CAR, {"mode": "default"}, style="pop_art")
        assert "#FFD400" in prompt
        assert "halftone" in prompt.lower()

    def test_custom_style_default_is_neutral_grey(self):
        # custom style with a style_ref fallback not needed — resolve returns custom
        # which has no default_bg → neutral grey clause.
        prompt, _ = build_sprite_prompt(
            self.CAR, {"mode": "default"}, style="custom",
            has_style_ref=True, style_ref_desc="watercolour wash",
        )
        assert "neutral light-grey" in prompt

    def test_non_default_mode_regression_color(self):
        # Blueprint is now a Technical look with a locked background (CHANGELOG 2026-12-11 "Looks ...
        # all locked_bg"), so the colour regression uses a style that still takes custom backgrounds.
        prompt, _ = build_sprite_prompt(
            self.CAR, {"mode": "color", "color": "#123456"}, style="pop_art"
        )
        assert "#123456" in prompt
        # Should NOT carry the pop-art default clause
        assert "#FFD400" not in prompt

    def test_non_default_mode_regression_scene(self):
        prompt, _ = build_sprite_prompt(
            self.CAR, {"mode": "scene", "setting": "coastal_road", "vibe": "golden_hour"},
            style="pop_art",
        )
        assert "coastal road" in prompt.lower()
        assert "#FFD400" not in prompt
