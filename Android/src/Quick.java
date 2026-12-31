package io.venom.agent;
import android.service.quicksettings.TileService;
import android.os.Build;
import android.content.Intent;

public class Quick extends TileService {
    public void onClick() {
        super.onClick();
        if(Build.VERSION.SDK_INT>=34) startActivityAndCollapse(Widget.launch(this));
        else startActivityAndCollapse(new Intent(this,Home.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
    }
}
