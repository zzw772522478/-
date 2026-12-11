"""Validate generated competition boards and match tiebreaks."""
import unittest
from collections import Counter
from match import make_map, SEEDS, distances
from summarize import summarize


class CompetitionTests(unittest.TestCase):
    def test_development_maps_meet_section_three(self):
        for style, seed in enumerate(SEEDS["dev"]):
            rows, spawns, zones = make_map(seed, style)
            grid = "".join(rows)
            self.assertEqual(grid, grid[::-1])
            boost = {p for zone in zones for p in zone["cells"]}
            self.assertEqual(boost, {(40-x,40-y) for x,y in boost})
            markers = {z["marker"] for z in zones}
            self.assertEqual(len(markers),3)
            ds = [distances(grid,y*41+x) for x,y in spawns]
            self.assertEqual(len(ds[0]),len(grid)-Counter(grid)["#"])
            shortest = min(v for k,v in ds[0].items() if ds[1][k]==v)
            for z in zones:
                x,y = z["marker"]
                k = y*41+x
                self.assertIn((x,y),z["cells"])
                self.assertEqual(ds[0][k],ds[1][k])
                self.assertLessEqual(ds[0][k],shortest+2)
                self.assertTrue(all(grid[b*41+a]!="#" for a,b in z["cells"]))
            for x,y in spawns:
                for i in range(-4,5):
                    for j in range(-4,5):
                        self.assertNotEqual(grid[(y+j)*41+x+i],"#")
                        self.assertNotIn((x+i,y+j),markers)

    def test_forfeit_score_omitted_from_six_game_tiebreak(self):
        rows = [dict(seed=seed,names=names,winner=names[0],settled=600,
                     score=[2,1],lead=[8,3],time_us=[20,22],errors=[0,0])
                for seed in (1,2,3) for names in (["a","b"],["b","a"])]
        rows[0].update(settled=400,score=[1000,1],errors=[0,10])
        result = summarize(rows)
        self.assertEqual(result["winner"],"b")
        self.assertEqual(result["totals"]["a"]["score"],7)


if __name__=="__main__":
    unittest.main()
