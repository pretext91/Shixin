# Shixin · Windows distribution

The Shixin application is subject to LICENSE. Third-party code retains its own terms.

* Qt, PySide6 Essentials and Shiboken6 6.12.1 are dynamically loaded under LGPL v3. See LGPL-3.0-only.txt and GPL-3.0-only.txt. Get the matching upstream source from [Qt](https://code.qt.io/cgit/qt/qtbase.git/tree/?h=v6.12.1) and [Qt for Python](https://code.qt.io/cgit/pyside/pyside-setup.git/tree/?h=v6.12.1). Module sources are available from the [Qt archives](https://download.qt.io/archive/qt/). Use the v6.12.1 tag of each corresponding Qt module.
* You may replace these libraries and reverse engineer for debugging your modifications. Close Shixin, back up the application directory, replace the matching ABI-compatible DLLs and bindings under _internal, then restart. The Shixin license does not restrict these rights.
* CPython includes its own notices in Python.txt. See PyInstaller.txt for the bootloader license and exception.

Source and build instructions are at https://github.com/pretext91/Shixin .
