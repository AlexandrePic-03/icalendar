import inspect
import string
import unittest

import hypothesis.strategies as st
from hypothesis import given, settings

from icalendar import Component
from icalendar.parser import Contentline, Contentlines, Parameters
from icalendar.tests.fuzzed import fuzz_component_propertie


def printable_characters(**kw):
    return st.text(st.characters(blacklist_categories=("Cc", "Cs"), **kw))


key = st.text(string.ascii_letters + string.digits, min_size=1)
value = printable_characters(blacklist_characters='\\;:"')


class TestFuzzing(unittest.TestCase):
    @given(
        lines=st.lists(st.tuples(key, st.dictionaries(key, value), value), min_size=1)
    )
    @settings(max_examples=10**3)
    def test_main(self, lines):
        cl = Contentlines()
        for key, params, value in lines:
            try:
                params = Parameters(**params)  # noqa: PLW2901
            except TypeError:
                # Happens when there is a random parameter 'self'...
                continue
            cl.append(Contentline.from_parts(key, params, value))
        cl.append("")

        assert Contentlines.from_ical(cl.to_ical()) == cl

    def test_all_component_propertie_are_inspected(self):
        factory = Component._get_component_factory()

        for component_class in factory.values():
            component = component_class()

            if component.name == "VTIMEZONE":
                # VTIMEZONE is a special case, it requires a TZID to be set
                component.add("TZID", "Europe/Paris")

            inspected = fuzz_component_propertie(component)

            expected = {
                name
                for name in dir(type(component))
                if isinstance(inspect.getattr_static(type(component), name), property)
            }

            assert inspected == expected
