package tech.yildiz.boru;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.widget.RemoteViews;

/** 🧩 Ana ekran widget'ı: "BÖRÜ'ye sor" çubuğu, 🎙️ sesli sohbet ve 📸 fotoğraf çek. */
public class BoruWidget extends AppWidgetProvider {

    private static PendingIntent eylem(Context c, String ne, int kod) {
        Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse("boru:" + ne), c, MainActivity.class);
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        return PendingIntent.getActivity(c, kod, i,
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    @Override
    public void onUpdate(Context c, AppWidgetManager yonetici, int[] kimlikler) {
        for (int id : kimlikler) {
            RemoteViews v = new RemoteViews(c.getPackageName(), R.layout.widget_boru);
            v.setOnClickPendingIntent(R.id.widget_sor, eylem(c, "yeni", 1));
            v.setOnClickPendingIntent(R.id.widget_sesli, eylem(c, "sesli", 2));
            v.setOnClickPendingIntent(R.id.widget_kamera, eylem(c, "kamera", 3));
            yonetici.updateAppWidget(id, v);
        }
    }
}
