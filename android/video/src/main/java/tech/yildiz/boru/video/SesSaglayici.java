package tech.yildiz.boru.video;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;

import java.io.File;
import java.io.FileNotFoundException;

/**
 * Altyazı için çıkarılan sesleri yalnızca BÖRÜ'ye, yalnızca o istek için (geçici okuma izniyle)
 * açar. Dışa kapalıdır; başka uygulama bu dosyalara erişemez.
 */
public final class SesSaglayici extends ContentProvider {
    static final String YETKI = "tech.yildiz.boru.video.ses";

    static File klasor(android.content.Context c) {
        File k = new File(c.getCacheDir(), "altyazi");
        //noinspection ResultOfMethodCallIgnored
        k.mkdirs();
        return k;
    }

    static Uri uri(File f) {
        return Uri.parse("content://" + YETKI + "/" + f.getName());
    }

    private File dosya(Uri u) throws FileNotFoundException {
        String ad = u.getLastPathSegment();
        if (ad == null || ad.contains("/") || ad.contains("..")) throw new FileNotFoundException();
        File f = new File(klasor(getContext()), ad);
        if (!f.isFile()) throw new FileNotFoundException(ad);
        return f;
    }

    @Override public boolean onCreate() { return true; }

    @Override
    public ParcelFileDescriptor openFile(Uri uri, String mod) throws FileNotFoundException {
        return ParcelFileDescriptor.open(dosya(uri), ParcelFileDescriptor.MODE_READ_ONLY);
    }

    @Override
    public Cursor query(Uri uri, String[] s, String w, String[] a, String o) {
        MatrixCursor c = new MatrixCursor(new String[]{OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE});
        try {
            File f = dosya(uri);
            c.addRow(new Object[]{f.getName(), f.length()});
        } catch (FileNotFoundException ignored) {
            // boş sonuç
        }
        return c;
    }

    @Override public String getType(Uri uri) { return "audio/mp4"; }
    @Override public Uri insert(Uri uri, ContentValues v) { return null; }
    @Override public int delete(Uri uri, String w, String[] a) { return 0; }
    @Override public int update(Uri uri, ContentValues v, String w, String[] a) { return 0; }
}
