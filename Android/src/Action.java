package io.venom.agent;
import android.app.*;
import android.content.*;
import android.os.*;
import org.json.*;

public class Action extends BroadcastReceiver {
    private static Notification.Action button(Context ctx,int id,String cmd,long epoch){
        Intent intent=new Intent(ctx,Action.class).setAction(cmd).putExtra("job",id).putExtra("epoch",epoch);
        PendingIntent pending=PendingIntent.getBroadcast(ctx,id,intent,PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);
        Notification.Action.Builder b=new Notification.Action.Builder((android.graphics.drawable.Icon)null,cmd.equals("pause")?"Pause":"Resume",pending);
        if(Build.VERSION.SDK_INT>=31&&cmd.equals("resume"))b.setAuthenticationRequired(true);
        return b.build();
    }
    static void publish(Context ctx,JSONObject newest,String summary,boolean control){
        if(newest==null)return;
        NotificationManager manager=(NotificationManager)ctx.getSystemService(Context.NOTIFICATION_SERVICE);
        if(!manager.areNotificationsEnabled())return;
        SharedPreferences prefs=ctx.getSharedPreferences("operator",0);
        int id=newest.optInt("id");
        String state=newest.optString("status");
        Notification.Builder pub=new Notification.Builder(ctx,"missions").setSmallIcon(R.drawable.venom).setContentTitle("Venom Agent").setContentText("Mission update · Open to review").setContentIntent(Widget.launch(ctx));
        Notification.Builder full=new Notification.Builder(ctx,"missions").setSmallIcon(R.drawable.venom).setContentTitle("Venom Agent").setContentText(summary).setContentIntent(Widget.launch(ctx)).setVisibility(Notification.VISIBILITY_PRIVATE).setAutoCancel(true);
        if(control && ("paused".equals(state)||"queued".equals(state)||"running".equals(state))){
            String cmd="paused".equals(state)?"resume":"pause";
            Notification.Action a=button(ctx,id,cmd,prefs.getLong("epoch",0));
            full.addAction(a);
            if("pause".equals(cmd)&&prefs.getBoolean("lockPause",false))pub.addAction(a);
        }
        full.addAction(new Notification.Action.Builder((android.graphics.drawable.Icon)null,"Review",Widget.launch(ctx)).build());
        manager.notify(12,full.setPublicVersion(pub.build()).build());
    }
    public void onReceive(Context ctx,Intent i){
        String cmd=i.getAction();
        if(!"resume".equals(cmd)&&!"pause".equals(cmd))return;
        SharedPreferences prefs=ctx.getSharedPreferences("operator",0);
        if(i.getLongExtra("epoch",-1)!=prefs.getLong("epoch",0))return;
        if(((KeyguardManager)ctx.getSystemService(Context.KEYGUARD_SERVICE)).isDeviceLocked()&&(!"pause".equals(cmd)||!prefs.getBoolean("lockPause",false)))return;
        final PendingResult result=goAsync();
        String address=prefs.getString("address",""),key=prefs.getString("token","");
        new Thread(()->{
            try{
                Home.request(address,key,new JSONObject().put("op","control").put("id",i.getIntExtra("job",0)).put("cmd",cmd));
                prefs.edit().putString("status","Action sent · "+cmd).apply();
                Widget.refresh(ctx);
                ((NotificationManager)ctx.getSystemService(Context.NOTIFICATION_SERVICE)).cancel(12);
            }catch(Exception e){
                prefs.edit().putString("status","Check mission in app").apply();Widget.refresh(ctx);
            }finally{result.finish();}
        }).start();
    }
}
