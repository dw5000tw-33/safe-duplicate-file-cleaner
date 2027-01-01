"""Create a disposable synthetic fixture for the DEV GUI. No real file reads."""
from pathlib import Path
from uuid import uuid4
root=Path(__file__).resolve().parent/'test-artifacts'/('demo-'+uuid4().hex[:10])
a=root/'A';b=root/'B';(a/'protected').mkdir(parents=True);b.mkdir()
for p,content in [(a/'protected'/'keep.txt',b'one'),(b/'same-content.bin',b'one'),(a/'meeting.txt',b'two'),(b/'meeting-copy.txt',b'two'),(b/'meeting-copy.dat',b'two'),(a/'same-name.txt',b'alpha'),(b/'same-name.txt',b'beta')]:p.write_bytes(content)
print("Primary:",a,"\nOther:",b,"\nProtected:",a/'protected')

