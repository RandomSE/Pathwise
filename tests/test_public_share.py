"""pw1 share wrapper and mailto draft. Nothing in here sends mail."""

import unittest
from urllib.parse import quote

from pathwise.pre_game import (
    candidate_name_field_visible,
    candidate_play_button_label,
    candidate_play_disabled,
)
from pathwise.session_seed import (
    classify_seed_input,
    decode_recruiter_seed,
    encode_public_share,
    encode_recruiter_seed,
    parse_public_share,
    build_results_mailto,
)

EMAIL = "recruiter@example.com"


def _body(name: str, code: str) -> str:
    return (
        f"Candidate: {name}\n"
        f"Code: {code}\n"
        "Attach the file you downloaded: pathwise-results.html\n"
        "This is an in-game session report. It is not an employment assessment."
    )


class TestPublicShare(unittest.TestCase):
    def test_wrapper_uses_existing_digit_code(self):
        modifiers = ["rainy_roads"]
        digit = encode_recruiter_seed(42, "easy", 2, modifiers=modifiers)
        share = encode_public_share(42, "easy", 2, EMAIL, modifiers=modifiers)
        self.assertEqual(share, f"pw1.{digit}.{EMAIL}")
        parsed = parse_public_share(share)
        self.assertEqual(parsed.digit_code, digit)
        self.assertEqual(parsed.email, EMAIL)
        self.assertEqual(parsed.payload, decode_recruiter_seed(digit))

    def test_presets_and_round_bounds_match_digit_encoder(self):
        for preset, rounds in (("easy", 1), ("normal", 3), ("hard", 5)):
            digit = encode_recruiter_seed(7, preset, rounds)
            share = encode_public_share(7, preset, rounds, EMAIL)
            self.assertEqual(parse_public_share(share).payload, decode_recruiter_seed(digit))

    def test_v8_digit_code_round_trip(self):
        digit = encode_recruiter_seed(123456, "normal", 3, version=8)
        self.assertEqual(len(digit), 10)
        share = encode_public_share(123456, "normal", 3, EMAIL, version=8)
        parsed = parse_public_share(share)
        self.assertEqual(parsed.digit_code, digit)
        self.assertEqual(parsed.payload.map_seed, 123456)
        self.assertEqual(parsed.email, EMAIL)

    def test_empty_modifiers_match_encoder_default(self):
        digit = encode_recruiter_seed(0, "normal", 1)
        share = encode_public_share(0, "normal", 1, EMAIL)
        self.assertEqual(share, f"pw1.{digit}.{EMAIL}")
        self.assertEqual(parse_public_share(share).payload.modifiers, frozenset())

    def test_digit_only_v8_and_v9_have_no_email(self):
        v8 = encode_recruiter_seed(99, "hard", 1, version=8)
        v9 = encode_recruiter_seed(99, "hard", 1)
        self.assertEqual(len(v9) in (12, 13), True)
        for digit in (v8, v9):
            parsed = parse_public_share(digit)
            self.assertEqual(parsed.digit_code, digit)
            self.assertIsNone(parsed.email)
            self.assertEqual(parsed.payload, decode_recruiter_seed(digit))

    def test_invalid_email_rejected(self):
        for bad in (
            "nodomain",
            "two@@example.com",
            "has space@example.com",
            "a@b",
            "a@b.c" + ("o" * 250),
            " recruiter@example.com",
            "",
        ):
            with self.assertRaises(ValueError):
                encode_public_share(1, "normal", 1, bad)
        digit = encode_recruiter_seed(1, "normal", 1)
        self.assertIsNone(parse_public_share(f"pw1.{digit}.not-an-email"))
        self.assertIsNone(parse_public_share(f"pw1.{digit}.a@b"))
        self.assertIsNone(parse_public_share(f"pw1.{digit}.has space@example.com"))

    def test_malformed_wrapper_rejected(self):
        self.assertIsNone(parse_public_share(""))
        self.assertIsNone(parse_public_share("   "))
        self.assertIsNone(parse_public_share("pw2.9110000000001.a@b.co"))
        self.assertIsNone(parse_public_share("pw1.notdigits.a@b.co"))
        self.assertIsNone(parse_public_share("pw1..a@b.co"))

    def test_email_at_length_cap_is_valid(self):
        local = "a" * 248
        email = f"{local}@b.co"
        self.assertEqual(len(email), 253)
        share = encode_public_share(1, "normal", 1, email)
        self.assertEqual(parse_public_share(share).email, email)

    def test_candidate_gate_uses_digit_portion(self):
        share = encode_public_share(5, "normal", 2, EMAIL)
        digit = parse_public_share(share).digit_code
        self.assertTrue(candidate_name_field_visible(digit))
        state = classify_seed_input(digit)
        self.assertEqual(candidate_play_button_label(state), "Play set seed")
        self.assertTrue(candidate_play_disabled(state, name_text=""))
        self.assertFalse(candidate_play_disabled(state, name_text="Ada"))

    def test_empty_seed_is_random_play(self):
        state = classify_seed_input("")
        self.assertFalse(candidate_name_field_visible(""))
        self.assertFalse(candidate_play_disabled(state, name_text=""))
        self.assertEqual(candidate_play_button_label(state), "Play random seed")
        self.assertIsNone(parse_public_share(""))


class TestResultsMailto(unittest.TestCase):
    def test_draft_encodes_address_name_and_template(self):
        code = encode_public_share(5, "easy", 1, EMAIL)
        result = build_results_mailto(EMAIL, name="Ada", code=code)
        subject = "Pathwise results from Ada"
        body = _body("Ada", code)
        expected = "mailto:" + EMAIL + "?subject=" + quote(subject) + "&body=" + quote(body)
        self.assertFalse(result.overflow)
        self.assertEqual(result.address, EMAIL)
        self.assertEqual(result.url, expected)
        self.assertLessEqual(len(result.url), 1800)
        self.assertIn("pathwise-results.html", result.body)
        self.assertNotIn("base64", result.url)
        self.assertIn("not an employment assessment", result.body)

    def test_empty_name_uses_a_candidate(self):
        result = build_results_mailto(EMAIL, name="", code="8110000001")
        self.assertIn("Pathwise results from a candidate", result.subject)
        self.assertIn("Candidate: a candidate", result.body)
        self.assertEqual(result.address, EMAIL)

    def test_name_strips_breaks_and_caps_at_80(self):
        name = "Ann\r\n" + ("B" * 100)
        result = build_results_mailto(EMAIL, name=name, code="8110000001")
        self.assertNotIn("\r", result.subject)
        self.assertNotIn("\n", result.subject)
        self.assertIn("Ann" + ("B" * 77), result.subject)
        self.assertNotIn("B" * 78, result.subject)
        self.assertNotIn("\r", result.body.split("Code:")[0])
        self.assertNotIn("\n\n", result.body.split("Code:")[0])

    def test_long_code_falls_back_to_copyable_draft(self):
        code = "9" * 2000
        result = build_results_mailto(EMAIL, name="Ada", code=code)
        self.assertTrue(result.overflow)
        self.assertIsNone(result.url)
        self.assertEqual(result.address, EMAIL)
        self.assertIn(EMAIL, result.draft)
        self.assertIn("Pathwise results from Ada", result.draft)
        self.assertIn(code, result.draft)
        self.assertIn("pathwise-results.html", result.draft)
        self.assertIn("not an employment assessment", result.draft)
