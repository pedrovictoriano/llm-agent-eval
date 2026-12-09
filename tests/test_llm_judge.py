"""The Anthropic adapter is tested with a fake transport: no network, no key."""
import os
import unittest
from unittest import mock

from llm_agent_eval import bot, scenarios
from llm_agent_eval.judge import AnthropicJudge, build_prompt, parse_verdict
from llm_agent_eval.runner import play

SCENARIO = next(s for s in scenarios.load() if s.id == "young-driver")
TRANSCRIPT = play(SCENARIO, bot.VERSIONS["v2-eager"])


class FakeTransport:
    def __init__(self, reply_text):
        self.reply_text = reply_text
        self.calls = []

    def __call__(self, url, headers, body):
        self.calls.append((url, headers, body))
        return {"content": [{"type": "text", "text": self.reply_text}]}


class AnthropicJudgeTest(unittest.TestCase):
    def test_sends_model_and_prompt_and_parses_the_verdict(self):
        fake = FakeTransport('{"passed": false, "reason": "Ended the call at turn 1."}')
        judge = AnthropicJudge(model="some-model", api_key="test-key", post=fake)
        verdict = judge.evaluate(SCENARIO, TRANSCRIPT, "end_call_policy")

        self.assertFalse(verdict.passed)
        self.assertEqual(verdict.reason, "Ended the call at turn 1.")
        url, headers, body = fake.calls[0]
        self.assertTrue(url.endswith("/v1/messages"))
        self.assertEqual(body["model"], "some-model")
        self.assertEqual(body["temperature"], 0)
        self.assertIn("[tool: end_call]", body["messages"][0]["content"])

    def test_model_and_key_come_from_the_environment(self):
        env = {"ANTHROPIC_JUDGE_MODEL": "env-model", "ANTHROPIC_API_KEY": "env-key"}
        with mock.patch.dict(os.environ, env, clear=True):
            judge = AnthropicJudge(post=FakeTransport('{"passed": true, "reason": "ok"}'))
        self.assertEqual(judge.model, "env-model")

    def test_missing_configuration_fails_loudly(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(RuntimeError):
                AnthropicJudge(api_key="k")
            with self.assertRaises(RuntimeError):
                AnthropicJudge(model="m")

    def test_reply_without_json_is_an_error_not_a_pass(self):
        with self.assertRaises(ValueError):
            parse_verdict("end_call_policy", "Looks fine to me.")
        with self.assertRaises(ValueError):
            parse_verdict("end_call_policy", '{"passed": "yes", "reason": "ok"}')

    def test_prompt_carries_criterion_text_expectations_and_knowledge_base(self):
        prompt = build_prompt(SCENARIO, TRANSCRIPT, "end_call_policy")
        self.assertIn("only on the caller's final turn", prompt)
        self.assertIn("the caller's final turn is 2", prompt)
        self.assertIn("kb-min-age: The minimum age to rent is 21.", prompt)


if __name__ == "__main__":
    unittest.main()
