package io.venom.agent;
import android.app.*;
import android.appwidget.*;
import android.content.*;
import android.widget.RemoteViews;

public class Widget extends AppWidgetProvider {
    static PendingIntent launch(Context c) {
        return PendingIntent.getActivity(c,0,new Intent(c,Home.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT);
    }
    public void onUpdate(Context c,AppWidgetManager m,int[] ids) {
        RemoteViews v=new RemoteViews(c.getPackageName(),R.layout.widget);
        v.setOnClickPendingIntent(R.id.wrapper,launch(c));
        v.setTextViewText(R.id.result,c.getSharedPreferences("operator",0).getString("status","Open mission control"));
        m.updateAppWidget(ids,v);
    }
    static void refresh(Context c) {
        AppWidgetManager m=AppWidgetManager.getInstance(c);
        new Widget().onUpdate(c,m,m.getAppWidgetIds(new ComponentName(c,Widget.class)));
    }
}
