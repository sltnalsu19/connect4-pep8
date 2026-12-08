# Refleksiya: PEP 8 refaktorinqi

## Nəyi dəyişdim
Orijinal kodda `flake8` 22 xəta tapdı, hamısı E501 (sətir 79 simvoldan uzun) idi.
Uzun sətirləri bir neçə sətrə böldüm. Bundan başqa, bütün funksiya və siniflərə
docstring əlavə etdim və kodu oxunaqlı etmək üçün bir neçə dəyişiklik etdim:

- `5`, `2`, `-4` kimi "sehrli ədədləri" adlandırılmış sabitlərə çevirdim
  (`THREE_SCORE`, `TWO_SCORE`, `BLOCK_SCORE`, `WIN_LENGTH`).
- `evaluate` funksiyasındakı dörd təkrarlanan dövrü bir `iter_windows`
  funksiyasında birləşdirdim.
- Uzun `minimax` funksiyasını `max_value` və `min_value` hissələrinə böldüm.
- `text_game` funksiyasından giriş və çıxış hissələrini ayrı funksiyalara çıxardım.

## Nə öyrəndim
Qısa sətirlər və kiçik funksiyalar kodu oxumağı xeyli asanlaşdırır.
`flake8` gözlə görmədiyim problemləri tez tapdı. Başa düşdüm ki, üslub
qaydaları "gözəllik" üçün deyil, komanda ilə işləyəndə kodun hamı üçün
eyni cür oxunması üçündür.

## Nə dəyişmədi
Oyunun davranışı eyni qaldı. Refaktordan sonra `flake8` heç bir xəta
göstərmir (`lint_after.txt` boşdur) və 17 unit testin hamısı keçir.
