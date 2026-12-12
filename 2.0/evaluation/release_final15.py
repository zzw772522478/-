from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'yyglm_final15'
FILES=('bot.json','CMakeLists.txt','strategy.hpp','core_reader.hpp','crystal.hpp','finals_tactics.hpp')
DEST=HERE/'final15-results'/'yyglm_final15.zip'
DEST.parent.mkdir(exist_ok=True)
with ZipFile(DEST,'w',compression=ZIP_DEFLATED) as archive:
    for name in FILES:archive.write(SOURCE/name,name)
with ZipFile(DEST) as archive:
    assert archive.testzip() is None
    assert all(archive.read(name)==(SOURCE/name).read_bytes() for name in FILES)
print(DEST)
