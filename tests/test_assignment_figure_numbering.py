from copy import deepcopy
from types import SimpleNamespace
from app.services.targeted_assignments import attempt_presentation


def test_assignment_figure_caption_uses_subset_order_without_mutating_saved_source():
    def item(figure, key):
        return SimpleNamespace(snapshot={'assets':[{'storage_key':key}],
            'presentation':{'figure_no':figure,'cluster_positions':[1,2,3,5,6,7,8,9,10]}})
    rows=[item(1,'airways'), item(None,'tissue'), item(1,'airways'), item(2,'spiro')]
    saved=deepcopy([r.snapshot for r in rows])
    assert attempt_presentation(rows[0],rows)['cluster_positions']==[1,3]
    assert attempt_presentation(rows[2],rows)['cluster_positions']==[1,3]
    assert attempt_presentation(rows[3],rows)['cluster_positions']==[4]
    assert attempt_presentation(rows[1],rows)['figure_no'] is None
    assert [r.snapshot for r in rows]==saved
