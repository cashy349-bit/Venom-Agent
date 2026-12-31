package io.venom.agent;

import android.app.*;
import android.view.*;
import android.content.*;
import android.os.*;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.provider.Settings;
import android.widget.TextView;

public class Overlay extends Service {
    private WindowManager mgr;
    private TextView bubble;
    public IBinder onBind(Intent i){return null;}
    public int onStartCommand(Intent i,int flags,int id){
        if (!Settings.canDrawOverlays(this) || i==null || "stop".equals(i.getAction())){
            stopSelf();return START_NOT_STICKY;
        }
        NotificationManager nm=(NotificationManager)getSystemService(NOTIFICATION_SERVICE);
        nm.createNotificationChannel(new NotificationChannel("floating","Floating assistant",NotificationManager.IMPORTANCE_LOW));
        PendingIntent exit=PendingIntent.getService(this,8,new Intent(this,Overlay.class).setAction("stop"),PendingIntent.FLAG_IMMUTABLE);
        startForeground(88,new Notification.Builder(this,"floating").setSmallIcon(R.drawable.venom).setContentTitle("Venom shortcut").setContentText("Tap the bubble to open missions. Hold it to close.").setOngoing(true).addAction(new Notification.Action.Builder(null,"Hide",exit).build()).build());
        if(bubble!=null)return START_NOT_STICKY;
        mgr=(WindowManager)getSystemService(WINDOW_SERVICE);
        int size=(int)(52*getResources().getDisplayMetrics().density);
        WindowManager.LayoutParams p=new WindowManager.LayoutParams(size,size,WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,PixelFormat.TRANSLUCENT);
        p.gravity=Gravity.TOP|Gravity.LEFT;p.x=28;p.y=180;
        bubble=new TextView(this);bubble.setText("V");bubble.setGravity(Gravity.CENTER);bubble.setTextSize(24);bubble.setTypeface(Typeface.DEFAULT_BOLD);bubble.setTextColor(0xff082721);bubble.setContentDescription("Open Venom missions");
        GradientDrawable bg=new GradientDrawable();bg.setShape(GradientDrawable.OVAL);bg.setColor(0xff70efbe);bubble.setBackground(bg);
        bubble.setOnClickListener(v->startActivity(new Intent(this,Home.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_CLEAR_TOP)));
        bubble.setOnTouchListener(new View.OnTouchListener(){
            float x,y;int left,top;long start;boolean dragged;
            public boolean onTouch(View v, MotionEvent e){
                if(e.getAction()==MotionEvent.ACTION_DOWN){x=e.getRawX();y=e.getRawY();left=p.x;top=p.y;start=e.getEventTime();dragged=false;}
                if(e.getAction()==MotionEvent.ACTION_MOVE){
                    int dx=(int)(e.getRawX()-x),dy=(int)(e.getRawY()-y);
                    if(Math.abs(dx)+Math.abs(dy)>12)dragged=true;
                    if(dragged){p.x=Math.max(0,left+dx);p.y=Math.max(0,top+dy);mgr.updateViewLayout(bubble,p);}
                }
                if(e.getAction()==MotionEvent.ACTION_UP&&!dragged){
                    if(e.getEventTime()-start>650)stopSelf();else v.performClick();
                }
                return true;
            }
        });
        try{mgr.addView(bubble,p);}catch(RuntimeException e){bubble=null;stopSelf();}
        return START_NOT_STICKY;
    }
    public void onDestroy(){if(bubble!=null&&mgr!=null)mgr.removeView(bubble);super.onDestroy();}
}
