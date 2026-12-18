package tech.yildiz.boru;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;

import java.io.File;
import java.io.FileNotFoundException;

/**
 * 📸 Fotoğraf çek: kamera uygulaması çektiği fotoğrafı buraya yazar, WebView buradan okur.
 * Yalnızca tek bir geçici dosya (önbellek klasöründe) sunulur; dışarıya açık değildir,
 * kamera uygulamasına izin her çekimde yalnızca o adres için verilir.
 */
public class KameraSaglayici extends ContentProvider {
    static final String DOSYA = "foto.jpg";

    static Uri adres(Context c) {
        return Uri.parse("content://" + c.getPackageName() + ".kamera/" + DOSYA);
    }

    static File dosya(Context c) {
        File klasor = new File(c.getCacheDir(), "kamera");
        //noinspection ResultOfMethodCallIgnored
        klasor.mkdirs();
        return new File(klasor, DOSYA);
    }

    @Override
    public boolean onCreate() {
        return true;
    }

    private File coz(Uri uri) throws FileNotFoundException {
        if (!DOSYA.equals(uri.getLastPathSegment()) || getContext() == null) {
            throw new FileNotFoundException(uri.toString());
        }
        return dosya(getContext());
    }

    @Override
    public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
        return ParcelFileDescriptor.open(coz(uri), ParcelFileDescriptor.parseMode(mode));
    }

    @Override
    public Cursor query(Uri uri, String[] projection, String selection, String[] args, String sort) {
        File f;
        try {
            f = coz(uri);
        } catch (FileNotFoundException e) {
            return null;
        }
        MatrixCursor c = new MatrixCursor(new String[]{OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE});
        c.addRow(new Object[]{DOSYA, f.length()});
        return c;
    }

    @Override
    public String getType(Uri uri) {
        return "image/jpeg";
    }

    @Override
    public Uri insert(Uri uri, ContentValues values) {
        throw new UnsupportedOperationException();
    }

    @Override
    public int delete(Uri uri, String selection, String[] args) {
        throw new UnsupportedOperationException();
    }

    @Override
    public int update(Uri uri, ContentValues values, String selection, String[] args) {
        throw new UnsupportedOperationException();
    }
}
