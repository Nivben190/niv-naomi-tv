package com.hila.livetv;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.net.wifi.WifiManager;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;
import androidx.media3.common.AudioAttributes;
import androidx.media3.common.C;
import androidx.media3.common.MediaItem;
import androidx.media3.exoplayer.ExoPlayer;

/** Keeps a channel playing (as sound) while the phone's screen is off or the app is in the background. */
public class PlaybackService extends Service {
    static final String CH = "playback", STOP = "com.hila.livetv.STOP", NATIVE = "com.hila.livetv.NATIVE", HALT = "com.hila.livetv.HALT";
    static boolean nativeOn;
    private ExoPlayer player;
    private PowerManager.WakeLock cpu;
    private WifiManager.WifiLock wifi;

    @Override public IBinder onBind(Intent i) { return null; }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        String act = intent != null ? intent.getAction() : null;
        if (STOP.equals(act)) {
            halt();
            if (MainActivity.instance != null) MainActivity.instance.stopFromNotification();
            stopSelf(); return START_NOT_STICKY;
        }
        if (HALT.equals(act)) { halt(); return START_NOT_STICKY; }
        String name = intent != null && intent.getStringExtra("name") != null ? intent.getStringExtra("name") : "";
        NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        if (Build.VERSION.SDK_INT >= 26 && nm.getNotificationChannel(CH) == null)
            nm.createNotificationChannel(new NotificationChannel(CH, "ניגון ברקע", NotificationManager.IMPORTANCE_LOW));
        int pf = Build.VERSION.SDK_INT >= 23 ? PendingIntent.FLAG_IMMUTABLE : 0;
        PendingIntent open = PendingIntent.getActivity(this, 0, new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP), pf);
        PendingIntent stop = PendingIntent.getService(this, 1, new Intent(this, PlaybackService.class).setAction(STOP), pf);
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(this, CH) : new Notification.Builder(this);
        b.setSmallIcon(R.mipmap.ic_launcher).setContentTitle("Niv and Naomi TV").setContentText(name.isEmpty() ? "מנגן" : "מנגן: " + name)
                .setContentIntent(open).setOngoing(true).addAction(0, "עצירה", stop);
        if (Build.VERSION.SDK_INT >= 29) startForeground(7, b.build(), ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK);
        else startForeground(7, b.build());
        try {
            if (cpu == null) { cpu = ((PowerManager) getSystemService(POWER_SERVICE)).newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "hilatv:play"); cpu.acquire(6 * 3600 * 1000L); }
            if (wifi == null) { wifi = ((WifiManager) getApplicationContext().getSystemService(WIFI_SERVICE)).createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, "hilatv:play"); wifi.acquire(); }
        } catch (Exception ignored) {}
        if (NATIVE.equals(act) && intent.getStringExtra("url") != null) playNative(intent.getStringExtra("url"));
        return START_NOT_STICKY;
    }

    /** The page's player is asleep in the background: play the same stream here, sound only. */
    private void playNative(String url) {
        try {
            halt();
            player = new ExoPlayer.Builder(this).build();
            player.setAudioAttributes(new AudioAttributes.Builder().setUsage(C.USAGE_MEDIA).setContentType(C.AUDIO_CONTENT_TYPE_MOVIE).build(), true);
            player.setWakeMode(C.WAKE_MODE_NETWORK);
            player.setMediaItem(MediaItem.fromUri(url));
            player.prepare(); player.play();
            nativeOn = true;
        } catch (Exception e) { nativeOn = false; }
    }
    private void halt() {
        nativeOn = false;
        if (player != null) { try { player.stop(); player.release(); } catch (Exception ignored) {} player = null; }
    }

    @Override
    public void onDestroy() {
        halt();
        try { if (cpu != null && cpu.isHeld()) cpu.release(); } catch (Exception ignored) {}
        try { if (wifi != null && wifi.isHeld()) wifi.release(); } catch (Exception ignored) {}
        super.onDestroy();
    }
}
