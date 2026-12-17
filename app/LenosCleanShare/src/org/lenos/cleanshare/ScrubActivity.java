package org.lenos.cleanshare;

import android.app.Activity;
import android.content.ClipData;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.provider.MediaStore;
import android.view.View;
import android.widget.Button;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

import androidx.core.content.FileProvider;

import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

/** Share target that removes metadata before handing images to another app. */
public class ScrubActivity extends Activity {
    private static final int MAX_IMAGES = 20;

    private final ExecutorService mExecutor = Executors.newSingleThreadExecutor();
    private final Handler mMain = new Handler(Looper.getMainLooper());
    private final ArrayList<Uri> mSources = new ArrayList<>();

    private TextView mStatus;
    private ProgressBar mProgress;
    private Button mShare;
    private Button mSave;
    private Button mCancel;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_scrub);
        mStatus = findViewById(R.id.status);
        mProgress = findViewById(R.id.progress);
        mShare = findViewById(R.id.share);
        mSave = findViewById(R.id.save);
        mCancel = findViewById(R.id.cancel);

        collectSources(getIntent());
        mCancel.setOnClickListener(v -> finish());
        if (mSources.isEmpty()) {
            mStatus.setText(R.string.scrub_nothing);
            setButtonsEnabled(false);
        } else if (mSources.size() > MAX_IMAGES) {
            mStatus.setText(R.string.scrub_too_many);
            setButtonsEnabled(false);
        } else {
            mShare.setOnClickListener(v -> process(false));
            mSave.setOnClickListener(v -> process(true));
            setButtonsEnabled(true);
        }
    }

    private void collectSources(Intent intent) {
        if (intent == null) {
            return;
        }
        if (Intent.ACTION_SEND_MULTIPLE.equals(intent.getAction())) {
            ArrayList<Uri> uris = intent.getParcelableArrayListExtra(Intent.EXTRA_STREAM, Uri.class);
            if (uris != null) {
                for (Uri uri : uris) addSource(uri);
            }
        } else {
            addSource(intent.getParcelableExtra(Intent.EXTRA_STREAM, Uri.class));
        }
    }

    private void addSource(Uri uri) {
        if (uri != null && ContentResolver.SCHEME_CONTENT.equals(uri.getScheme())) {
            mSources.add(uri);
        }
    }

    private void process(boolean save) {
        setButtonsEnabled(false);
        mProgress.setVisibility(View.VISIBLE);
        mStatus.setText(R.string.scrub_working);
        mExecutor.execute(() -> {
            final List<ImageScrubber.Result> results = new ArrayList<>();
            final List<Uri> saved = new ArrayList<>();
            try {
                clearOldShareFiles();
                for (Uri source : mSources) {
                    if (Thread.currentThread().isInterrupted()) throw new IOException("canceled");
                    results.add(ImageScrubber.scrub(this, source));
                }
                if (save) {
                    for (ImageScrubber.Result result : results) {
                        if (Thread.currentThread().isInterrupted()) {
                            throw new IOException("canceled");
                        }
                        saved.add(saveToMediaStore(result));
                    }
                }
                mMain.post(() -> {
                    if (isFinishing() || isDestroyed()) {
                        if (!save) deleteCopies(results);
                        return;
                    }
                    mProgress.setVisibility(View.GONE);
                    if (save) {
                        mStatus.setText(getString(R.string.scrub_saved, results.size()));
                        setButtonsEnabled(false);
                    } else {
                        mStatus.setText(R.string.scrub_shared);
                        share(results);
                    }
                });
            } catch (Exception e) {
                for (Uri target : saved) getContentResolver().delete(target, null, null);
                mMain.post(() -> {
                    if (isFinishing() || isDestroyed()) return;
                    mProgress.setVisibility(View.GONE);
                    setButtonsEnabled(true);
                    mStatus.setText(R.string.scrub_failed);
                    Toast.makeText(this, R.string.scrub_failed, Toast.LENGTH_LONG).show();
                });
                if (!save) deleteCopies(results);
            } finally {
                if (save) deleteCopies(results);
            }
        });
    }

    private void share(List<ImageScrubber.Result> results) {
        final ArrayList<Uri> uris = new ArrayList<>();
        String type = results.get(0).mimeType;
        for (ImageScrubber.Result result : results) {
            uris.add(FileProvider.getUriForFile(this, getPackageName() + ".files", result.file));
            if (!type.equals(result.mimeType)) {
                type = "image/*";
            }
        }
        final Intent intent;
        if (uris.size() == 1) {
            intent = new Intent(Intent.ACTION_SEND).putExtra(Intent.EXTRA_STREAM, uris.get(0));
        } else {
            intent = new Intent(Intent.ACTION_SEND_MULTIPLE).putParcelableArrayListExtra(
                    Intent.EXTRA_STREAM, uris);
        }
        intent.setType(type);
        final ClipData clip = ClipData.newRawUri("", uris.get(0));
        for (int i = 1; i < uris.size(); i++) {
            clip.addItem(new ClipData.Item(uris.get(i)));
        }
        intent.setClipData(clip);
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        startActivity(Intent.createChooser(intent, getString(R.string.scrub_title)));
    }

    private Uri saveToMediaStore(ImageScrubber.Result result) throws IOException {
        final ContentValues values = new ContentValues();
        values.put(MediaStore.Images.Media.DISPLAY_NAME, result.file.getName());
        values.put(MediaStore.Images.Media.MIME_TYPE, result.mimeType);
        values.put(MediaStore.Images.Media.RELATIVE_PATH,
                Environment.DIRECTORY_PICTURES + "/lenOS");
        values.put(MediaStore.Images.Media.IS_PENDING, 1);
        final Uri target = getContentResolver().insert(
                MediaStore.Images.Media.getContentUri(MediaStore.VOLUME_EXTERNAL_PRIMARY), values);
        if (target == null) {
            throw new IOException("unable to create MediaStore entry");
        }
        try (FileInputStream in = new FileInputStream(result.file);
             OutputStream out = getContentResolver().openOutputStream(target)) {
            if (out == null) {
                throw new IOException("unable to open MediaStore entry");
            }
            final byte[] buffer = new byte[16 * 1024];
            int read;
            while ((read = in.read(buffer)) != -1) {
                out.write(buffer, 0, read);
            }
        } catch (IOException | RuntimeException e) {
            getContentResolver().delete(target, null, null);
            throw e;
        }
        try {
            values.clear();
            values.put(MediaStore.Images.Media.IS_PENDING, 0);
            if (getContentResolver().update(target, values, null, null) != 1) {
                throw new IOException("unable to publish the sanitized copy");
            }
        } catch (IOException | RuntimeException e) {
            getContentResolver().delete(target, null, null);
            throw e;
        }
        return target;
    }

    private void clearOldShareFiles() {
        final long cutoff = System.currentTimeMillis() - TimeUnit.DAYS.toMillis(1);
        final File[] expired = ImageScrubber.cacheDirectory(this)
                .listFiles(file -> file.lastModified() < cutoff);
        if (expired != null) for (File file : expired) file.delete();
    }

    private void deleteCopies(List<ImageScrubber.Result> copies) {
        for (ImageScrubber.Result copy : copies) copy.file.delete();
    }

    private void setButtonsEnabled(boolean enabled) {
        mShare.setEnabled(enabled);
        mSave.setEnabled(enabled);
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        mExecutor.shutdownNow();
    }
}
