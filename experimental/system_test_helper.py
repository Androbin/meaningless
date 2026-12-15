import os
import sys
import time
sys.path.append('../')
from meaningless import WebExtractor, YAMLDownloader, yaml_file_interface
from meaningless.utilities import common


# Kept in sync with test/system_tests_bible_translations.py. Local to this helper so common.py
# only exposes TRANSLATIONS_WITH_OMITTED_PASSAGES for the downloader.
_OMITTED_PASSAGE_CHECKS = (
    ('Matthew', 'Mateo', ((9, 34), (12, 47), (17, 21), (18, 11), (21, 44), (23, 14))),
    ('Mark', 'Marcos', ((7, 16), (9, 44), (9, 46), (11, 26), (15, 28), (16, 9), (16, 20))),
    ('Luke', 'Lucas', ((17, 36), (22, 20), (22, 43), (22, 44), (23, 17), (24, 12), (24, 40))),
    ('John', 'Juan', ((5, 4), (7, 53), (8, 11))),
    ('Acts', 'Hechos', ((8, 37), (15, 34), (24, 7), (28, 29))),
    ('Romans', 'Romanos', ((16, 24),)),
)


def write_baseline(folder, translation, search, index):
    """
    Writes a file to a specific folder containing the contents of a given passage from the Bible Gateway site.
    Files are prefixed with 'passage_baseline_'

    :param folder: Output directory where the passage is written to
    :type folder: str
    :param translation: Translation code. For example, 'NIV', 'ESV', 'NLT'
    :type translation: str
    :param search: Text to search for on the Bible Gateway site
    :type search: str
    :param index: The baseline index, appended to the end of the file name
    :type index: int
    """
    bible = WebExtractor(translation=translation)
    baseline_folder = f'{folder}/{translation}/'
    if not os.path.exists(baseline_folder):
        os.makedirs(baseline_folder, exist_ok=True)
    baseline_file = f'{baseline_folder}/passage_baseline_{index}.txt'
    with open(baseline_file, 'w', encoding='utf-8') as destination:
        result = bible.search(search)
        print(result)
        destination.write(result)


def write_passage(folder, translation, book, chapter, passage):
    """
    Writes a file to a specific folder containing the contents of a given passage.
    This requires a YAML file of the book to be available in the same folder.

    :param folder: Output directory where the passage is written to
    :type folder: str
    :param translation: Translation code. For example, 'NIV', 'ESV', 'NLT'
    :type translation: str
    :param book: Name of the book
    :type book: str
    :param chapter: Chapter number
    :type chapter: int
    :param passage: Passage number
    :type passage: int
    """
    passage_file = f'{folder}/{translation}/passage_{book}_{chapter}_{passage}.txt'
    with open(passage_file, 'w', encoding='utf-8') as destination:
        book_file_path = f'{folder}/{translation}/{book}.yaml'
        result = yaml_file_interface.read(book_file_path)[book][chapter][passage].strip()
        print(result)
        destination.write(result)


if __name__ == "__main__":
    # Run this section when run as a standalone script. Don't run this part when being imported.
    download_translation = input('Enter a translation code (this will be converted to UPPERCASE): ').upper()
    output_folder = input('Enter the full directory name where files should be written to: ')
    # Remove stage numbers to skip over them
    stages = [1, 2, 3, 4]

    continue_message = 'Strike the Enter or Return key to continue.'
    input(f'Stage 1: Test data for baseline passages. {continue_message}')
    if 1 in stages:
        # English names resolve for Hebrew, Greek and the Orthodox Jewish Bible. Spanish keeps its own names.
        translation_contains_ot = common.get_chapter_count('Genesis', download_translation) > 0 or \
            common.get_chapter_count('Génesis', download_translation) > 0
        translation_contains_nt = common.get_chapter_count('Matthew', download_translation) > 0 or \
            common.get_chapter_count('Mateo', download_translation) > 0
        if translation_contains_nt:
            write_baseline(output_folder, download_translation, 'Revelation 21:25', 0)
            write_baseline(output_folder, download_translation, 'Matthew 1:1 - 3', 1)
        if translation_contains_ot:
            write_baseline(output_folder, download_translation, 'Nehemiah 7:40 - 42', 2)
            write_baseline(output_folder, download_translation, 'Psalm 32:4', 3)
        if translation_contains_nt:
            write_baseline(output_folder, download_translation, 'John 7:53', 4)
        if translation_contains_ot:
            write_baseline(output_folder, download_translation, 'Psalm 83', 5)
    input(f'Stage 1 completed. {continue_message}')

    input(f'Stage 2: Intermediate data for omitted-passage chapters. {continue_message}')
    use_spanish_names = common.get_translation_language(download_translation) == 'Español'
    books_with_omissions = []
    if 2 in stages:
        print('Note: Only the chapters that contain the checked verses are downloaded.')
        translation_folder = f'{output_folder}/{download_translation}'
        downloader = YAMLDownloader(translation=download_translation, enable_multiprocessing=False,
                                    default_directory=translation_folder)
        stage2_started = time.perf_counter()
        for english_book, spanish_book, verse_pairs in _OMITTED_PASSAGE_CHECKS:
            book = spanish_book if use_spanish_names else english_book
            if common.get_chapter_count(book, download_translation) <= 0:
                continue
            books_with_omissions.append(book)
            chapters = sorted({chapter for chapter, _passage in verse_pairs})
            downloader.download_chapters(book, chapters[0], chapters[-1])
        print(f'Stage 2 downloads completed in {time.perf_counter() - stage2_started:.1f}s '
              f'({len(books_with_omissions)} books, sequential chapter spans).')
    input(f'Stage 2 completed. {continue_message}')

    input(f'Stage 3: Test data for omitted passages. {continue_message}')
    if 3 in stages:
        for english_book, spanish_book, verse_pairs in _OMITTED_PASSAGE_CHECKS:
            book = spanish_book if use_spanish_names else english_book
            if book not in books_with_omissions:
                continue
            print(f'----------------- {book} -----------------')
            for chapter, passage in verse_pairs:
                write_passage(output_folder, download_translation, book, chapter, passage)
    input(f'Stage 3 completed. {continue_message}')

    input(f'Stage 4: Clean up intermediate files. {continue_message}')
    if 4 in stages:
        for removable_book in books_with_omissions:
            os.remove(f'{output_folder}/{download_translation}/{removable_book}.yaml')
    input(f'Stage 4 completed. {continue_message}')
