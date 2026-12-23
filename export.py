# زرار تصدير محمي: لو تجهيز الملف فشل بنعرض السبب بدل ما التطبيق يقع


def safe_download(area, label, make, filename, mime, key):
    """Show a Prepare button; build the file only when clicked, then show the download button.
    make() returns the file bytes. If it fails, show a clear error instead of crashing the app."""
    # الملف بيتعمل لما المستخدم يدوس Prepare، وبعدها يظهر زرار التحميل
    if not area.button(f"Prepare {label}", key=key):
        return
    try:
        data = make()
    except Exception as error:
        area.error(f"Could not create the {label} file: {error}")
        return
    if not data:
        area.warning(f"The {label} file is empty: check the data or the filters, then try again.")
        return
    area.download_button(f"Download {label}", data, filename, mime, key=f"{key}_file", on_click="ignore")
