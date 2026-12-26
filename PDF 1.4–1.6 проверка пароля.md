# PDF 1.4–1.6: проверка пароля

## Воспроизведение

1. Установить зависимости:

```
pip install pikepdf pypdf reportlab pyhanko --break-system-packages
sudo apt-get update && sudo apt-get install -y hashcat
```

2. Скачать официальный экстрактор хешей:

```
curl -o pdf2john.py https://raw.githubusercontent.com/openwall/john/bleeding-jumbo/run/pdf2john.py
```

3. Сгенерировать тестовый набор:

```
python3 generate_test_pdfs.py --outdir test_data
```

4. Прогнать собственный чекер по всему набору:

```
python3 check_passwords.py --dir test_data --wordlist wordlist.txt
```

5. Запустить Hashcat по тому же словарю (по одному файлу — см. раздел «Наблюдения» о совместном запуске):

```
hashcat -m 10400 -a 0 hashes_R2.txt wordlist.txt --show
hashcat -m 10500 -a 0 hashes_R3.txt wordlist.txt --show
hashcat -m 10500 -a 0 hashes_R4.txt wordlist.txt --show
```

6. Сверить найденные пароли с `ground_truth.json` (используется только для проверки корректности экспериментатора, не самими программами).

## Результаты:

Оба метода нашли одни и те же 5 паролей из 6 на каждую ревизию; шестой (`zzNotInDict99`) не найден ни тем, ни другим — ожидаемо, так как его нет в словаре.

| Файл | R | Ожидаемый пароль | Свой скрипт | Время (свой), мс | Hashcat | Время (Hashcat), с |
| --- | --- | --- | --- | --- | --- | --- |
| sample\_R2\_1234 | 2 | 1234 | 1234 | 0.12 | 1234 | 2.16 |
| sample\_R2\_password | 2 | password | password | 0.12 | password | 2.13 |
| sample\_R2\_qwerty | 2 | qwerty | qwerty | 0.20 | qwerty | 2.02 |
| sample\_R2\_admin123 | 2 | admin123 | admin123 | 0.23 | admin123 | 2.10 |
| sample\_R2\_Secret42 | 2 | Secret42 | Secret42 | 0.40 | Secret42 | 2.06 |
| sample\_R2\_zzNotInDict99 | 2 | — (нет в словаре) | не найден | 0.40 | не найден | 2.12 |
| sample\_R3\_1234 | 3 | 1234 | 1234 | 1.11 | 1234 | 26.05 (холодный старт) |
| sample\_R3\_password | 3 | password | password | 2.20 | password | 2.68 |
| sample\_R3\_qwerty | 3 | qwerty | qwerty | 2.72 | qwerty | 2.49 |
| sample\_R3\_admin123 | 3 | admin123 | admin123 | 4.37 | admin123 | 2.67 |
| sample\_R3\_Secret42 | 3 | Secret42 | Secret42 | 5.56 | Secret42 | 2.51 |
| sample\_R3\_zzNotInDict99 | 3 | — (нет в словаре) | не найден | 7.46 | не найден | 2.66 |
| sample\_R4\_1234 | 4 | 1234 | 1234 | 1.08 | 1234 | 0.07 |
| sample\_R4\_password | 4 | password | password | 2.19 | password | 0.07 |
| sample\_R4\_qwerty | 4 | qwerty | qwerty | 2.64 | qwerty | 0.07 |
| sample\_R4\_admin123 | 4 | admin123 | admin123 | 4.25 | admin123 | 0.07 |
| sample\_R4\_Secret42 | 4 | Secret42 | Secret42 | 5.39 | Secret42 | 0.07 |
| sample\_R4\_zzNotInDict99 | 4 | — (нет в словаре) | не найден | 7.48 | не найден | 2.51 |

| Режим / ревизия | Hashcat, H/с | Свой Python-скрипт, попыток/с |
| --- | --- | --- |
| R2 (RC4-40, без итераций) | ≈ 955 700 | ≈ 22 000 |
| R3/R4 (128-бит, 50 итераций MD5) | ≈ 7 218 | ≈ 1 100–1 900 |

На этом CPU Hashcat быстрее собственного скрипта примерно в 4–40 раз.
