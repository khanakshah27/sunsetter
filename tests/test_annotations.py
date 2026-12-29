import unittest

from flakewarden.annotations import annotation


class AnnotationTests(unittest.TestCase):
    def test_values_cannot_start_a_new_command(self):
        line = annotation("error", "a::b,c", "x\n::set-output name=y::z 100%")
        self.assertNotIn("\n", line)
        self.assertEqual(line, "::error title=a%3A%3Ab%2Cc::x%0A::set-output name=y::z 100%25")


if __name__ == "__main__":
    unittest.main()
