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
