/*
 * SPDX-FileCopyrightText: 2026 The lenOS Project
 * SPDX-License-Identifier: Apache-2.0
 */
package org.lenos.privatedata;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageInfo;
import android.content.pm.PackageItemInfo;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.os.UserHandle;
import android.widget.ArrayAdapter;
import android.widget.LinearLayout;
import android.widget.ListView;
import android.widget.TextView;
import android.widget.Toast;

import com.android.internal.privacy.LenosPrivateDataSettings;

import java.text.Collator;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public final class PrivateDataActivity extends Activity {
    private static final int[] GROUPS = {
        LenosPrivateDataSettings.CONTACTS,
        LenosPrivateDataSettings.CALENDAR,
        LenosPrivateDataSettings.CALL_HISTORY,
        LenosPrivateDataSettings.CLIPBOARD,
    };

    private final ExecutorService mWorker = Executors.newSingleThreadExecutor();
    private volatile int mListGeneration;
    private ArrayAdapter<AppEntry> mApps;
    private TextView mStatus;
    private AlertDialog mChoices;

    private static final class AppEntry {
        final PackageInfo app;
        final String label;
        final String row;

        AppEntry(PackageInfo app, String label, String row) {
            this.app = app;
            this.label = label;
            this.row = row;
        }

        @Override
        public String toString() {
            return row;
        }
    }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        final LinearLayout body = new LinearLayout(this);
        body.setOrientation(LinearLayout.VERTICAL);
        final TextView intro = new TextView(this);
        final int padding = Math.round(16 * getResources().getDisplayMetrics().density);
        intro.setPadding(padding, padding, padding, padding);
        intro.setText(R.string.intro);
        body.addView(intro);

        mStatus = new TextView(this);
        mStatus.setPadding(padding, 0, padding, padding);
        body.addView(mStatus);
        final ListView list = new ListView(this);
        body.addView(list, new LinearLayout.LayoutParams(-1, 0, 1));
        setContentView(body);
        mApps = new ArrayAdapter<>(this, android.R.layout.simple_list_item_1);
        list.setAdapter(mApps);
        list.setEmptyView(mStatus);
        list.setOnItemClickListener((parent, view, position, id) -> {
            final AppEntry entry = mApps.getItem(position);
            if (entry != null) {
                loadChoices(entry);
            }
        });
    }

    @Override
    protected void onResume() {
        super.onResume();
        mStatus.setText(R.string.loading);
        // Only supersede list scans. Never interrupt a queued privacy-setting write.
        final int generation = ++mListGeneration;
        mWorker.execute(() -> loadApps(generation));
    }

    private void loadApps(int generation) {
        if (generation != mListGeneration) return;
        final PackageManager packages = getPackageManager();
        final List<AppEntry> entries = new ArrayList<>();
        for (PackageInfo app : packages.getInstalledPackages(0)) {
            if (generation != mListGeneration) return;
            final ApplicationInfo info = app.applicationInfo;
            if (info == null || info.isSystemApp() || info.isUpdatedSystemApp()) {
                continue;
            }
            final String label = info.loadSafeLabel(packages, 500,
                    PackageItemInfo.SAFE_LABEL_FLAG_FIRST_LINE
                            | PackageItemInfo.SAFE_LABEL_FLAG_TRIM).toString();
            entries.add(new AppEntry(app, label, getString(R.string.app_row, label,
                    app.packageName)));
        }
        entries.sort(Comparator.comparing((AppEntry entry) -> entry.label, Collator.getInstance())
                .thenComparing(entry -> entry.app.packageName));
        runOnUiThread(() -> {
            if (generation == mListGeneration && !isFinishing() && !isDestroyed()) {
                mApps.setNotifyOnChange(false);
                mApps.clear();
                mApps.addAll(entries);
                mApps.notifyDataSetChanged();
                mStatus.setText(R.string.empty);
            }
        });
    }

    private void loadChoices(AppEntry entry) {
        mWorker.execute(() -> {
            try {
                final int groups = LenosPrivateDataSettings.allowedGroups(
                        getContentResolver(), entry.app, UserHandle.myUserId());
                runOnUiThread(() -> {
                    if (!isFinishing() && !isDestroyed()) {
                        showChoices(entry, groups);
                    }
                });
            } catch (RuntimeException e) {
                showError(R.string.load_failed);
            }
        });
    }

    private void showChoices(AppEntry entry, int groups) {
        if (mChoices != null && mChoices.isShowing()) {
            return;
        }
        final String[] labels = {
            getString(R.string.contacts), getString(R.string.calendar),
            getString(R.string.call_history), getString(R.string.clipboard),
        };
        final boolean[] checked = new boolean[GROUPS.length];
        for (int i = 0; i < checked.length; i++) {
            checked[i] = (groups & GROUPS[i]) != 0;
        }
        mChoices = new AlertDialog.Builder(this)
                .setTitle(getString(R.string.allow_for_app, entry.row))
                .setMultiChoiceItems(labels, checked, (dialog, which, isChecked) ->
                        checked[which] = isChecked)
                .setNegativeButton(android.R.string.cancel, null)
                .setPositiveButton(R.string.save, (dialog, which) -> {
                    int allowed = 0;
                    for (int i = 0; i < checked.length; i++) {
                        if (checked[i]) {
                            allowed |= GROUPS[i];
                        }
                    }
                    final int selected = allowed;
                    mWorker.execute(() -> saveChoices(entry.app, selected));
                })
                .show();
    }

    private void saveChoices(PackageInfo selected, int groups) {
        try {
            final PackageInfo current = getPackageManager().getPackageInfo(selected.packageName, 0);
            if (current.firstInstallTime == selected.firstInstallTime
                    && LenosPrivateDataSettings.setAllowedGroups(getContentResolver(), current,
                            UserHandle.myUserId(), groups)) {
                return;
            }
        } catch (PackageManager.NameNotFoundException | RuntimeException e) {
            // The list may have become stale, or the setting could not be written.
        }
        showError(R.string.save_failed);
        loadApps(mListGeneration);
    }

    private void showError(int message) {
        runOnUiThread(() -> {
            if (!isFinishing() && !isDestroyed()) {
                Toast.makeText(this, message, Toast.LENGTH_LONG).show();
            }
        });
    }

    @Override
    protected void onDestroy() {
        ++mListGeneration;
        if (mChoices != null) {
            mChoices.dismiss();
        }
        mWorker.shutdown();
        super.onDestroy();
    }
}
