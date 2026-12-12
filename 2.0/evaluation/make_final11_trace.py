"""Generate a local-only trace header for the published final10."""
from pathlib import Path
evaluation=Path(__file__).resolve().parent
source=(evaluation.parent/'yyglm_final10'/'strategy.hpp').read_text(encoding='utf8')
before='const int d = guard_(tactical_move_(resource, critical));'
assert source.count(before)==1
source=source.replace('#include <algorithm>','#include <algorithm>\n#include <cstdio>')
source=source.replace(before,r'''const int tactical=tactical_move_(resource, critical);
        const int d=guard_(tactical);
        if(reply_planner_) std::fprintf(stderr,"%d %c %c %c %c\n",turn_number_,
            DIRECTIONS_[planned],DIRECTIONS_[resource],DIRECTIONS_[tactical],DIRECTIONS_[d]);''')
dest=evaluation/'build'/'trace10'/'strategy.hpp'
dest.parent.mkdir(parents=True,exist_ok=True)
dest.write_text(source,encoding='utf8')
