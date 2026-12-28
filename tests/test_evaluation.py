import unittest
from scripts.evaluate_course import summarize,RUBRIC


class Metrics(unittest.TestCase):
    def test_unknown_and_assisted_separate(self):
        def obs(status):
            return dict(case='408',variant='B',start='unknown',temperature='cold',first_transfer=status)
        report=summarize([obs(s) for s in ('pass','fail','assisted','missing')])[0]
        self.assertEqual(report['first_transfer']['valid'],2)
        self.assertEqual(report['first_transfer']['independent_pass'],1)
        self.assertEqual(report['next_day']['unknown'],4)
        self.assertIsNone(report['input_tokens'])

    def test_critical_error_overrides_score(self):
        row=dict(case='text',variant='B',start='strong',temperature='warm',
                 rubric=dict.fromkeys(RUBRIC,2), critical_error=True,tool_calls=15)
        report=summarize([row]*20)[0]
        self.assertFalse(report['quality'][0]['accepted'])
        self.assertEqual(report['tool_calls']['p95'],15)
