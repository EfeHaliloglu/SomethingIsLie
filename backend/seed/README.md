# Başlangıç setleri

`sets.json`: elle yazılmış 7 set (35 kart). Her kart İngilizce Vikipedi'nin sabitlenmiş bir revizyonuna (`oldid`) bağlıdır. `source_quote`, o revizyonun düz metninde **birebir** geçen bir ya da birkaç parçadan oluşur (parçalar ` […] ` ile ayrılır).

- `seed_src.py`: kartların kaynağı (metin, makale, alıntı parçaları, yalanın gerçeği).
- `build_seed.py`: MediaWiki API'den indirilmiş madde metinlerine (`wiki/*.json`, repoda yok) karşı her alıntıyı doğrular; tek bir alıntı eşleşmezse `sets.json` üretilmez.

Yüklemek için: `uv run python -m app.cli seed` (varsayılan başlangıç: bugünden 3 gün önce; `--start YYYY-MM-DD` ile değiştirilebilir). Var olan tarihler atlanır.
