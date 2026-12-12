"""Late source sections remain verifiable without replacing the retained document."""
import hashlib,json
from pathlib import Path
import pytest
from scripts import review_rm_course_bridge as review


def test_declared_excerpt_keeps_full_document_hash_and_rejects_tampering(tmp_path,monkeypatch):
 monkeypatch.setattr(review,'ROOT',tmp_path)
 folder=tmp_path/'data/review/academic-expansion-2027/scientific-sources';folder.mkdir(parents=True)
 content='x'*40000+'Useful late-section scientific text.'
 (folder/'retained.txt').write_text(content)
 record={'usable':True,'status':200,'sha256':'download-bytes-sha','text_file':'retained.txt'}
 (folder/'index.json').write_text(json.dumps({'https://example.org/original':record}))
 binding={'url':'https://example.org/original','title':'Original source','source_sha256':'download-bytes-sha','text_file':'retained.txt','text_sha256':hashlib.sha256(content.encode()).hexdigest(),'text_start':40000,'text_end':len(content)}
 result=review.source_support({'scientific_source_support':[binding]})
 assert result[0]['text']=='Useful late-section scientific text.'
 assert result[0]['retained_excerpt']=={'start':40000,'end':len(content)}
 (folder/'retained.txt').write_text(content+'Altered')
 with pytest.raises(AssertionError):review.source_support({'scientific_source_support':[binding]})
