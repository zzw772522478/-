#!/usr/bin/env python3
import sys
import zlib
from pathlib import Path


def build_dec_map() -> dict[str, int]:
    base = (
        "的一是在不了有和人这中大为上个国我以要他时来用们生到作地于出就分对成会可主发年动同工也能下过子说产种面而方后多定行学法所民得经十三之进着等部度家电力里如水化高自二理起小物现实加量都两体制机当使点从业本去把性好应开它合还因由其些然前外天政四日那社义事平形相全表间样与关各重新线内数正心反你明看原又么利比或但质气第向道命此变条只没结解问意建月公无系军很情者最立代想已通并提直题党程展五果料象员革位入常文总次品式活设及管特件长求老头基资边流路级少图山统接知较将组见计别她手角期根论运农指几九区强放决西被干做必战先回则任取据处队南给色光门即保治北造百规热领七海口东导器压志世金增争济阶油思术极交受联什认六共权收证改清己美再采转更单风切打白教速花带安场身车例真务具万每目至达走积示议声报斗完类八离华名确才科张信马节话米整空元况今集温传土许步群广石记需段研界拉林律叫且究观越织装影算低持音众书布复容儿须际商非验连断深难近矿千周委素技备半办青省列习响约支般史感劳便团往酸历市克何除消构府称太准精值号率族维划选标写存候毛亲快效斯院查江型眼王按格养易德展散片兴属服"
    )
    chars = []
    seen = set()
    for ch in base:
        if ch not in seen and "\u4e00" <= ch <= "\u9fff":
            chars.append(ch)
            seen.add(ch)
    for cp in range(0x4E00, 0x9FFF + 1):
        ch = chr(cp)
        if ch not in seen:
            chars.append(ch)
            seen.add(ch)
            if len(chars) == 4096:
                break
    return {ch: i for i, ch in enumerate(chars)}


def decode_from_zh(zh_text: str, dec_map: dict[str, int]) -> bytes:
    s = "".join(zh_text.split())
    buf = bytearray()
    for i in range(0, len(s), 2):
        v = (dec_map[s[i]] << 12) | dec_map[s[i + 1]]
        buf.extend([(v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF])
    pad = buf[0]
    end = len(buf) - pad if pad else len(buf)
    return zlib.decompress(bytes(buf[1:end]))


def main():
    in_dir = Path(sys.argv[1]) if len(sys.argv) >= 2 else Path(".")
    out_file = Path(sys.argv[2]) if len(sys.argv) >= 3 else Path("restored.json")

    parts = [in_dir / f"{i:03d}.json" for i in range(1, 5)]
    merged_zh = "".join(p.read_text(encoding="utf-8") for p in parts)
    dec_map = build_dec_map()
    restored = decode_from_zh(merged_zh, dec_map)
    out_file.write_bytes(restored)
    print(f"已还原到 {out_file} ({len(restored)} 字节)")


if __name__ == "__main__":
    main()
