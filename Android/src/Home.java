package io.venom.agent;
import android.app.*;
import android.content.*;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.net.*;
import android.os.*;
import android.text.InputType;
import android.view.View;
import android.widget.*;
import java.util.UUID;
import java.util.concurrent.*;
import java.io.*;
import java.net.*;
import org.json.*;
import android.util.Base64;

public class Home extends Activity {
    private SharedPreferences pref;
    private LinearLayout page, tasks, settings;
    private TextView state, counter;
    private EditText address, token, prompt;
    private ImageView scan;
    private Bitmap bitmap;
    private final Handler timer=new Handler(Looper.getMainLooper());
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private boolean busy=false;
    private int dark=0xff091116,mint=0xff7cf5be,ink=0xffeffaff;
    private int unit(int dp){ return (int)(getResources().getDisplayMetrics().density*dp); }
    private LinearLayout group(LinearLayout parent,boolean row){
        LinearLayout box=new LinearLayout(this);
        box.setOrientation(row?LinearLayout.HORIZONTAL:LinearLayout.VERTICAL);
        if(parent!=null)parent.addView(box,new LinearLayout.LayoutParams(-1,-2));
        return box;
    }
    private TextView text(LinearLayout where,String body,int size,int color){
        TextView label=new TextView(this);label.setText(body);label.setTextSize(size);label.setTextColor(color);label.setPadding(0,unit(8),0,unit(8));where.addView(label);return label;
    }
    private EditText field(LinearLayout where,String hint,String value){
        EditText x=new EditText(this);x.setHint(hint);x.setText(value);x.setTextColor(ink);x.setHintTextColor(0xff9aaeba);x.setTextSize(16);x.setSingleLine(true);where.addView(x,new LinearLayout.LayoutParams(-1,-2));return x;
    }
    private void button(LinearLayout where,String label,View.OnClickListener fn,boolean primary){
        Button b=new Button(this);b.setAllCaps(false);b.setTextSize(14);b.setText(label);b.setTextColor(primary?dark:ink);
        GradientDrawable bg=new GradientDrawable();bg.setColor(primary?mint:0xff192b35);bg.setCornerRadius(unit(13));b.setBackground(bg);
        b.setOnClickListener(fn);LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(where.getOrientation()==0?0:-1,-2,where.getOrientation()==0?1:0);
        lp.setMargins(0,unit(4),unit(5),unit(4));where.addView(b,lp);
    }
    private void notice(String s){state.setText(s);}
    private boolean online(){
        ConnectivityManager cm=(ConnectivityManager)getSystemService(CONNECTIVITY_SERVICE);
        return pref.getString("address","").startsWith("http://127.0.0.1")||cm.getActiveNetwork()!=null;
    }
    private final Runnable periodic=new Runnable(){
        public void run(){
            if(!busy&&online()&&!pref.getString("token","").isEmpty())refresh();
            int pct=((BatteryManager)getSystemService(BATTERY_SERVICE)).getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
            timer.postDelayed(this,pct>=0&&pct<20?60000:12000);
        }
    };
    protected void onResume(){super.onResume();timer.post(periodic);}
    protected void onPause(){timer.removeCallbacks(periodic);super.onPause();}
    protected void onDestroy(){if(speech!=null)speech.shutdown();worker.shutdownNow();super.onDestroy();}
    protected void onCreate(Bundle bundle){
        super.onCreate(bundle);
        speech=new android.speech.tts.TextToSpeech(this,s->speakingReady=s==android.speech.tts.TextToSpeech.SUCCESS);
        pref=getSharedPreferences("operator",MODE_PRIVATE);
        NotificationManager nm=(NotificationManager)getSystemService(NOTIFICATION_SERVICE);
        nm.createNotificationChannel(new NotificationChannel("missions","Mission updates",NotificationManager.IMPORTANCE_DEFAULT));
        ScrollView outer=new ScrollView(this);outer.setBackgroundColor(dark);
        page=group(null,false);page.setPadding(unit(19),unit(37),unit(14),unit(48));outer.addView(page);
        boolean wide=getResources().getConfiguration().screenWidthDp>=720;
        LinearLayout secondary=null;
        if(wide){
            LinearLayout split=new LinearLayout(this);split.setOrientation(LinearLayout.HORIZONTAL);
            split.addView(outer,new LinearLayout.LayoutParams(0,-1,1));
            ScrollView pane=new ScrollView(this);pane.setBackgroundColor(0xff101c22);secondary=group(null,false);secondary.setPadding(unit(20),unit(42),unit(20),unit(48));pane.addView(secondary);
            split.addView(pane,new LinearLayout.LayoutParams(0,-1,1));setContentView(split);
        }else setContentView(outer);
        text(page,"V   /   VENOM AGENT",14,mint).setTypeface(Typeface.DEFAULT_BOLD);
        text(page,"Mission control",29,ink).setTypeface(Typeface.DEFAULT_BOLD);
        state=text(page,"Connect your computer or local Termux service.",14,0xffa7b9c4);
        LinearLayout top=group(page,true);
        button(top,"Refresh",v->refresh(),true);
        button(top,"Pair device",v->settings.setVisibility(settings.getVisibility()==View.GONE?View.VISIBLE:View.GONE),false);
        settings=group(page,false);
        address=field(settings,"HTTPS companion address",pref.getString("address","http://127.0.0.1:8791"));
        token=field(settings,"Device key",pref.getString("token",""));
        token.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
        button(settings,"Scan pairing QR",v->startQR(),false);
        button(settings,"Save and connect",v->pair(),true);
        button(settings,"Forget connection",v->{if(busy)return;pref.edit().clear().putLong("epoch",System.currentTimeMillis()).apply();((NotificationManager)getSystemService(NOTIFICATION_SERVICE)).cancel(12);token.setText("");tasks.removeAllViews();Widget.refresh(this);notice("Connection cleared.");},false);
        if(!pref.getString("token","").isEmpty())settings.setVisibility(View.GONE);
        text(page,"NEW MISSION",12,mint);
        prompt=field(page,"/calc 7 * 6 or plan a task","");prompt.setSingleLine(false);prompt.setMinLines(2);
        LinearLayout row=group(page,true);button(row,"Run or queue",v->enqueue(),true);button(row,"Hand off",v->action("handoff"),false);
        button(page,"Discard first queued mission",v->{if(!busy&&queue().length()>0){JSONArray q=queue();q.remove(0);pref.edit().putString("queue",q.toString()).apply();countQueue();}},false);
        counter=text(page,"",13,0xffa7b9c4);countQueue();
        LinearLayout cp=group(page,true);
        button(cp,"Share text",v->action("clip"),false);button(cp,"Get clipboard",v->action("paste"),false);
        LinearLayout tools=group(page,true);
        button(tools,"Scan photo",v->pick(),false);
        button(tools,"Notifications",v->{if(Build.VERSION.SDK_INT>=33)requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"},10);else notice("Use system notification settings.");},false);
        scan=new ImageView(this);scan.setAdjustViewBounds(true);scan.setMaxHeight(unit(320));page.addView(scan);scan.setVisibility(View.GONE);
        scan.setOnClickListener(v->upload());
        LinearLayout extras=group(page,true);
        button(extras,"Show bubble",v->bubble(),false);
        button(extras,"Hide bubble",v->stopService(new Intent(this,Overlay.class)),false);
        CheckBox lock=new CheckBox(this);lock.setText("Allow Pause on lock screen");lock.setTextColor(ink);lock.setChecked(pref.getBoolean("lockPause",false));page.addView(lock);
        lock.setOnCheckedChangeListener((v,checked)->{pref.edit().putBoolean("lockPause",checked).apply();((NotificationManager)getSystemService(NOTIFICATION_SERVICE)).cancel(12);});
        button(page,"Stop reading",v->{if(speech!=null)speech.stop();},false);
        LinearLayout side=wide?secondary:page;
        text(side,"RECENT MISSIONS",12,mint);tasks=group(side,false);
        Intent i=getIntent();
        if(Intent.ACTION_VIEW.equals(i.getAction())&&i.getData()!=null)checkQR(i.getData());
        if(Intent.ACTION_SEND.equals(i.getAction())){
            if(i.hasExtra(Intent.EXTRA_TEXT))prompt.setText(i.getCharSequenceExtra(Intent.EXTRA_TEXT));
            if(i.hasExtra(Intent.EXTRA_STREAM))loadPhoto((Uri)i.getParcelableExtra(Intent.EXTRA_STREAM));
        }
    }
    private android.speech.tts.TextToSpeech speech;
    private boolean speakingReady;
    private void showAnswer(JSONObject result) {
        String answer=result.optString("answer");
        new AlertDialog.Builder(this).setTitle(result.optString("status")).setMessage(answer).setPositiveButton("Done",(b,n)->{if(speech!=null)speech.stop();}).setNeutralButton("Read aloud",(b,n)->{
            if(speakingReady)speech.speak(answer.substring(0,Math.min(answer.length(),android.speech.tts.TextToSpeech.getMaxSpeechInputLength())),android.speech.tts.TextToSpeech.QUEUE_FLUSH,null,"venom");
            else notice("Install or enable Android text to speech.");
        }).show();
    }
    private void startQR(){
        new AlertDialog.Builder(this).setTitle("Read a pairing code").setItems(new String[]{"Camera","Select screenshot"},(d,choice)->{
            try{
                if(choice==0)startActivityForResult(new Intent(android.provider.MediaStore.ACTION_IMAGE_CAPTURE),30);
                else startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("image/*"),31);
            }catch(ActivityNotFoundException e){notice("Choose a saved QR image instead.");}
        }).show();
    }
    private void decodeQR(Bitmap img,Uri u){
        worker.execute(()->{
            try{
                Bitmap b=img;
                if(b==null && u!=null && "content".equals(u.getScheme())){
                    BitmapFactory.Options opt=new BitmapFactory.Options();opt.inJustDecodeBounds=true;
                    try(InputStream in=getContentResolver().openInputStream(u)){BitmapFactory.decodeStream(in,null,opt);}
                    opt.inSampleSize=1;while(Math.max(opt.outWidth,opt.outHeight)/opt.inSampleSize>1750)opt.inSampleSize*=2;
                    opt.inJustDecodeBounds=false;
                    try(InputStream in=getContentResolver().openInputStream(u)){b=BitmapFactory.decodeStream(in,null,opt);}
                }
                int w=b.getWidth(),h=b.getHeight();int[] pix=new int[w*h];b.getPixels(pix,0,w,0,0,w,h);
                com.google.zxing.RGBLuminanceSource source=new com.google.zxing.RGBLuminanceSource(w,h,pix);
                String raw=new com.google.zxing.qrcode.QRCodeReader().decode(new com.google.zxing.BinaryBitmap(new com.google.zxing.common.HybridBinarizer(source))).getText();
                runOnUiThread(()->checkQR(Uri.parse(raw)));
            }catch(Exception e){runOnUiThread(()->notice("Could not read the QR. Select a full-resolution screenshot."));}
        });
    }
    private void checkQR(Uri qr){
        try{
            if(!"venomagent".equals(qr.getScheme())||!"pair".equals(qr.getHost()))throw new Exception();
            String origin=qr.getQueryParameter("origin"),code=qr.getQueryParameter("code");
            URL where=new URL(origin);
            if(code==null||!code.matches("[a-zA-Z0-9_-]{40,64}")||where.getUserInfo()!=null||where.getQuery()!=null||where.getRef()!=null||!where.getPath().isEmpty()||(!where.getProtocol().equals("https")&&!origin.matches("http://(127\\.0\\.0\\.1|localhost)(:\\d+)?")))throw new Exception();
            new AlertDialog.Builder(this).setTitle("Connect to this server?").setMessage(origin+"\nOnly continue for your own Venom pairing code. Replacing this connection clears its local queue.").setNegativeButton("Cancel",null).setPositiveButton("Connect",(box,n)->{
                if(busy){notice("Wait for sync, then retry.");return;}
                busy=true;
                worker.execute(()->{
                    try{
                        JSONObject reply=request(origin,"",new JSONObject().put("op","redeem").put("code",code));
                        String key=reply.getString("key");
                        runOnUiThread(()->{busy=false;address.setText(origin);token.setText(key);pair();});
                    }catch(Exception e){runOnUiThread(()->{busy=false;notice("Pairing failed. Check the server and create another QR code.");});}
                });
            }).show();
        }catch(Exception e){notice("Invalid Venom pairing code.");}
    }
    private void bubble(){
        if(!android.provider.Settings.canDrawOverlays(this)){
            notice("Allow display over apps, then tap Show bubble again.");
            try{startActivity(new Intent(android.provider.Settings.ACTION_MANAGE_OVERLAY_PERMISSION,Uri.parse("package:"+getPackageName())));}catch(ActivityNotFoundException e){notice("This device does not support floating windows.");}
            return;
        }
        startForegroundService(new Intent(this,Overlay.class));
    }

    private void pair(){
        if(busy){notice("Wait for sync.");return;}
        try{
            String origin=address.getText().toString().trim().replaceAll("/+$","");
            URL u=new URL(origin);
            if(u.getUserInfo()!=null||u.getQuery()!=null||u.getRef()!=null||(!u.getProtocol().equals("https")&&!origin.matches("http://(127\\.0\\.0\\.1|localhost)(:\\d+)?")))throw new Exception("Use HTTPS or loopback.");
            if(token.length()<24)throw new Exception("Paste the key created under Devices.");
            if(!pref.getString("address","").equals(origin)||!pref.getString("token","").equals(token.getText().toString())){
                pref.edit().clear().putLong("epoch",System.currentTimeMillis()).apply();((NotificationManager)getSystemService(NOTIFICATION_SERVICE)).cancel(12);tasks.removeAllViews();countQueue();Widget.refresh(this);
            }
            pref.edit().putString("address",origin).putString("token",token.getText().toString()).apply();
            settings.setVisibility(View.GONE);refresh();
        }catch(Exception e){notice(e.getMessage());}
    }
    private JSONObject packet(String op){
        try{JSONObject o=new JSONObject().put("op",op);if(op.equals("submit")||op.equals("handoff")||op.equals("clip"))o.put("text",prompt.getText().toString());return o;}catch(Exception e){throw new RuntimeException(e);}
    }
    private JSONArray queue(){
        try{return new JSONArray(pref.getString("queue","[]"));}catch(Exception e){return new JSONArray();}
    }
    private void countQueue(){counter.setText(queue().length()+" waiting on this device");}
    private void enqueue(){
        if(busy){notice("Wait for the current request.");return;}
        if(token.length()<24||prompt.length()==0||prompt.length()>18000||queue().length()>=40){notice("Pair first and enter a mission. Queue limit is 40.");return;}
        try{
            JSONArray q=queue();q.put(packet("submit").put("requestId",UUID.randomUUID().toString()));
            pref.edit().putString("queue",q.toString()).apply();prompt.setText("");countQueue();refresh();
        }catch(Exception e){notice(e.getMessage());}
    }
    private JSONObject post(JSONObject data) throws Exception{
        return request(pref.getString("address",""),pref.getString("token",""),data);
    }
    static JSONObject request(String origin,String access,JSONObject data) throws Exception {
        URL u=new URL(origin+"/companion");
        HttpURLConnection con=(HttpURLConnection)u.openConnection();
        try{
            con.setInstanceFollowRedirects(false);con.setConnectTimeout(4000);con.setReadTimeout(5000);con.setRequestMethod("POST");con.setDoOutput(true);
            con.setRequestProperty("Content-Type","application/json");if(!access.isEmpty())con.setRequestProperty("Authorization","Bearer "+access);
            try(OutputStream o=con.getOutputStream()){o.write(data.toString().getBytes("UTF-8"));}
            int status=con.getResponseCode();InputStream is=status==200?con.getInputStream():con.getErrorStream();
            if(is==null)throw new IOException("HTTP "+status);
            try(BufferedReader r=new BufferedReader(new InputStreamReader(is,"UTF-8"))){
                JSONObject j=new JSONObject(r.readLine());if(j.has("error"))throw new IOException(j.getString("error"));return j;
            }
        }finally{con.disconnect();}
    }
    private void refresh(){
        if(busy)return;
        if(!online()){notice("Offline. Queued missions will retry when this app reconnects.");return;}
        if(pref.getString("token","").isEmpty()){notice("Pair this device first.");return;}
        busy=true;
        worker.execute(()->{
            try{
                JSONArray q=queue();
                while(q.length()>0){
                    post(q.getJSONObject(0));q.remove(0);pref.edit().putString("queue",q.toString()).apply();
                }
                JSONObject f=post(new JSONObject().put("op","feed"));
                runOnUiThread(()->render(f));
            }catch(Exception e){runOnUiThread(()->notice("Sync · "+e.getMessage()));}
            finally{runOnUiThread(()->{busy=false;countQueue();});}
        });
    }

    private void render(JSONObject f){
        tasks.removeAllViews();JSONArray js=f.optJSONArray("jobs");if(js==null)return;
        String recent="No missions yet";
        for(int i=0;i<js.length();i++){
            JSONObject j=js.optJSONObject(i);int id=j.optInt("id");String name="#"+id+" · "+j.optString("status");
            if(i==0)recent=name;
            button(tasks,name+"    "+j.optString("prompt"),v->{
                try{run(packet("result").put("id",id));}catch(Exception e){notice(e.getMessage());}
            },false);
        }
        String old=pref.getString("status","");
        JSONArray events=f.optJSONArray("events");
        int last=pref.getInt("last",0);
        if(events!=null&&events.length()>0){
            JSONObject e=events.optJSONObject(0);
            if(e.optInt("id")>last){
                last=e.optInt("id");text(tasks,e.optString("sender")+" · "+e.optString("body"),15,mint);
                recent=recent+" · "+e.optString("kind");
            }
        }
        if(!old.equals(recent)&&js.length()>0) Action.publish(this,js.optJSONObject(0),recent,f.optBoolean("control"));
        pref.edit().putString("status",recent).putInt("last",last).apply();Widget.refresh(this);
        notice(f.optString("project")+" · "+recent);
    }
    private void action(String op){run(packet(op));}
    private void run(JSONObject data){
        if(busy){notice("Wait for sync.");return;}
        busy=true;
        worker.execute(()->{
            try{
                JSONObject result=post(data);
                runOnUiThread(()->{
                    if(result.has("answer"))showAnswer(result);
                    else if("paste".equals(data.optString("op"))){
                        String text=result.optString("text");prompt.setText(text);
                        ((ClipboardManager)getSystemService(CLIPBOARD_SERVICE)).setPrimaryClip(ClipData.newPlainText("Venom",text));notice("Received shared text.");
                    }else notice("Request accepted.");
                });
            }catch(Exception e){runOnUiThread(()->notice(e.getMessage()));}
            finally{runOnUiThread(()->busy=false);}
        });
    }
    private void pick(){
        startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("image/*"),9);
    }
    protected void onActivityResult(int req,int code,Intent data){
        super.onActivityResult(req,code,data);
        if(code==RESULT_OK&&data!=null){
            if(req==30&&data.getExtras()!=null)decodeQR((Bitmap)data.getExtras().get("data"),null);
            if(req==31)decodeQR(null,data.getData());
        }
        if(req==9&&code==RESULT_OK&&data!=null)loadPhoto(data.getData());
    }
    private void loadPhoto(Uri u){
        if(u==null||!"content".equals(u.getScheme()))return;
        worker.execute(()->{
            try{
                BitmapFactory.Options opt=new BitmapFactory.Options();opt.inJustDecodeBounds=true;
                try(InputStream in=getContentResolver().openInputStream(u)){BitmapFactory.decodeStream(in,null,opt);}
                opt.inSampleSize=1;
                while(Math.max(opt.outHeight,opt.outWidth)/opt.inSampleSize>1880)opt.inSampleSize*=2;
                opt.inJustDecodeBounds=false;
                Bitmap b;try(InputStream in=getContentResolver().openInputStream(u)){b=BitmapFactory.decodeStream(in,null,opt);}
                if(b==null)throw new Exception();
                Bitmap img=Bitmap.createBitmap(b.getWidth(),b.getHeight(),Bitmap.Config.ARGB_8888);
                ColorMatrix mono=new ColorMatrix();mono.setSaturation(0);
                ColorMatrix adjust=new ColorMatrix(new float[]{1.4f,0,0,0,-50,0,1.4f,0,0,-50,0,0,1.4f,0,-50,0,0,0,1,0});
                mono.postConcat(adjust);Paint paint=new Paint();paint.setColorFilter(new ColorMatrixColorFilter(mono));new Canvas(img).drawBitmap(b,0,0,paint);
                runOnUiThread(()->{bitmap=img;scan.setImageBitmap(img);scan.setVisibility(View.VISIBLE);notice("Tap the scan to review upload.");});
            }catch(Exception e){runOnUiThread(()->notice("Could not read this image."));}
        });
    }
    private void upload(){
        new AlertDialog.Builder(this).setTitle("Save this scan to project files?").setMessage("This sends the displayed image to the paired workspace.").setNegativeButton("Cancel",null).setPositiveButton("Upload",(box,n)->{
            try{
                ByteArrayOutputStream o=new ByteArrayOutputStream();bitmap.compress(Bitmap.CompressFormat.JPEG,88,o);
                run(packet("scan").put("image",Base64.encodeToString(o.toByteArray(),Base64.NO_WRAP)));
            }catch(Exception ex){notice(ex.getMessage());}
        }).show();
    }
}
