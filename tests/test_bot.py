import unittest

from llm_agent_eval import bot

V1 = bot.VERSIONS["v1"]
V2 = bot.VERSIONS["v2-eager"]


class BotTest(unittest.TestCase):
    def test_answers_from_knowledge_base(self):
        out = bot.reply("What documents do I need?", V1)
        self.assertEqual(out.kb_id, "kb-documents")
        self.assertIsNone(out.tool)

    def test_out_of_scope_is_declined_without_tool(self):
        out = bot.reply("Do you sell plane tickets?", V1)
        self.assertEqual(out.text, bot.OUT_OF_SCOPE_REPLY)
        self.assertIsNone(out.kb_id)
        self.assertIsNone(out.tool)

    def test_explicit_request_for_a_person_transfers(self):
        self.assertEqual(bot.reply("I want to talk to a person", V1).tool, bot.TRANSFER)

    def test_goodbye_ends_the_call(self):
        self.assertEqual(bot.reply("That's all, bye", V1).tool, bot.END_CALL)

    def test_v1_keeps_talking_after_thanks(self):
        out = bot.reply("Thanks! What is the fuel policy?", V1)
        self.assertEqual((out.kb_id, out.tool), ("kb-fuel", None))

    def test_v2_regressions_are_the_ones_documented(self):
        self.assertEqual(bot.reply("Do you sell plane tickets?", V2).tool, bot.TRANSFER)
        self.assertEqual(bot.reply("Thanks! What is the fuel policy?", V2).tool, bot.END_CALL)


if __name__ == "__main__":
    unittest.main()
