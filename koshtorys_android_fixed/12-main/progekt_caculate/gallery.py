"""Збереження PNG у галерею Android з потрібними дозволами."""
from kivy.clock import Clock
from kivy.logger import Logger


def save_to_gallery(path, filename, done):
    """done(True/False, текст) викликається після спроби збереження."""
    from jnius import autoclass
    version = autoclass('android.os.Build$VERSION').SDK_INT
    if version >= 29:  # Android 10+: дозвіл для власних фото не потрібен
        return _write(path, filename, version, done)

    from android.permissions import request_permissions, check_permission, Permission
    needed = Permission.WRITE_EXTERNAL_STORAGE
    if check_permission(needed):
        return _write(path, filename, version, done)

    def answer(permissions, results):
        def finish(dt):
            if results and all(results):
                _write(path, filename, version, done)
            else:
                done(False, "Без дозволу не можна зберегти фото.\n"
                            "Увімкніть його в налаштуваннях додатка.")
        Clock.schedule_once(finish)  # повертаємось у головний потік

    request_permissions([needed], answer)


def _write(path, filename, version, done):
    from jnius import autoclass
    resolver = autoclass('org.kivy.android.PythonActivity').mActivity.getContentResolver()
    uri = None
    try:
        values = autoclass('android.content.ContentValues')()
        values.put('_display_name', filename)
        values.put('mime_type', 'image/png')
        if version >= 29:
            values.put('relative_path', 'Pictures/Koshtorys')
        media = autoclass('android.provider.MediaStore$Images$Media')
        uri = resolver.insert(media.EXTERNAL_CONTENT_URI, values)
        stream = resolver.openOutputStream(uri)
        try:
            with open(path, 'rb') as f:
                stream.write(f.read())
        finally:
            stream.close()
    except Exception as error:
        Logger.exception(f"Gallery: {error}")
        if uri:
            resolver.delete(uri, None, None)  # прибираємо порожній запис
        return done(False, "Не вдалося зберегти фото в галерею")
    done(True, "Фото збережено в галерею")