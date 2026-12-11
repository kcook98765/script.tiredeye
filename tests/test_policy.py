import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'script.tiredeye'))
from resources.lib.policy import corner_rect,media_context

class TiredEyePolicy(unittest.TestCase):
    def test_corners(self):
        for w,h in [(64,64),(610,490),(575,505),(534,151)]:
            self.assertEqual(corner_rect((9,10,w,h),0),(9,10,w,h))
            self.assertEqual([corner_rect((0,0,w,h),n) for n in range(1,5)],
                [(42,44,w,h),(1878-w,44,w,h),(42,1036-h,w,h),(1878-w,1036-h,w,h)])
    def test_episode_metadata(self):
        labels={'Year':'2025','Season':'0','Episode':'9','TVShowTitle':'Lantern District'}
        getter=lambda fields:next((labels[k] for k in fields if labels.get(k)),'')
        self.assertEqual(media_context('episode','Blue Lantern',getter),'S00E09 · 2025 · Lantern District')
        labels.update(Season='-1',Year='0')
        self.assertEqual(media_context('episode','Blue Lantern',getter),'Episode 9 · Lantern District')
        labels.clear()
        self.assertEqual(media_context('movie','A Map of Stars',getter),'')
    def test_movie_year(self):
        self.assertEqual(media_context('movie','A Map of Stars',lambda f:'1978' if f==('Year',) else ''),'1978')

class ScrollTimeout(unittest.TestCase):
    def test_long_text_waits_for_actual_bottom_and_read_time(self):
        from resources.lib.policy import auto_minimize_due
        self.assertFalse(auto_minimize_due(45,0,5,True,None,8))
        self.assertFalse(auto_minimize_due(47.99,0,5,True,40,8))
        self.assertTrue(auto_minimize_due(48,0,5,True,40,8))

    def test_timer_still_applies_if_text_finishes_early(self):
        from resources.lib.policy import auto_minimize_due
        self.assertFalse(auto_minimize_due(20,0,30,True,6,8))
        self.assertTrue(auto_minimize_due(30,0,30,True,6,8))

    def test_disabled_timeout_and_normal_timer(self):
        from resources.lib.policy import auto_minimize_due
        self.assertFalse(auto_minimize_due(999,0,0,True,6,8))
        self.assertFalse(auto_minimize_due(4.99,0,5,False,None,8))
        self.assertTrue(auto_minimize_due(5,0,5,False,None,8))

    def test_first_pass_stops_at_exact_bottom_instead_of_wrapping(self):
        from resources.lib.policy import scroll_offset
        self.assertEqual(scroll_offset(0,61,50,1000,once=True),0)
        self.assertEqual(scroll_offset(3.5,61,50,1000,once=True),48)
        self.assertEqual(scroll_offset(4,61,50,1000,once=True),61)
        self.assertEqual(scroll_offset(50,61,50,1000,once=True),61)
        self.assertEqual(scroll_offset(11.8,61,50,1000),0)
        self.assertEqual(scroll_offset(50,61,50,0,once=True),0)
        self.assertEqual(scroll_offset(50,0,50,1000,once=True),0)

    def test_adjustable_pause_default_and_limits(self):
        from resources.lib.policy import auto_minimize_due, post_scroll_seconds
        from xml.etree import ElementTree
        settings=ElementTree.parse(Path(__file__).resolve().parents[1]/
                                   "script.tiredeye/resources/settings.xml")
        control=settings.find(".//setting[@id='post_scroll_hold']")
        self.assertEqual(len(control.attrib['lvalues'].split('|')),10)
        self.assertEqual(post_scroll_seconds(int(control.attrib['default'])),3)
        self.assertEqual([post_scroll_seconds(i) for i in range(10)],list(range(1,11)))
        self.assertEqual([post_scroll_seconds(i) for i in (-1,10,99)],[3,3,3])
        for seconds in (1,3,10):
            self.assertFalse(auto_minimize_due(40+seconds-.01,0,5,True,40,seconds))
            self.assertTrue(auto_minimize_due(40+seconds,0,5,True,40,seconds))
