import unittest,json
from gate3.mapping import *
class T(unittest.TestCase):
 def test_projection(self):
  m=MappingArtifact('m','mapping_artifact','d',('p',),'RETAIN','AVAILABLE',HOP_SOURCE_PTS_TO_FRAME,'identity',{},(0,1),0,'att');r=m.to_record();self.assertIsInstance(r['validated_sample'],list);self.assertEqual(r['exactness'],'exact');json.dumps(r)
 def test_bad_method(self):
  with self.assertRaises(ValueError):MappingArtifact('m','mapping_artifact','d',('p',),'R','A',HOP_SOURCE_PTS_TO_FRAME,'exact',{},(0,),0,'att')
