// SPDX-License-Identifier: Apache-2.0
package lab.lenos.doppelprobe;

import android.app.Activity;
import android.os.Bundle;
import android.widget.TextView;

/** Uses synthetic inputs only. No permissions or test-only access to the runtime. */
public final class Probe extends Activity {
    public static String echo(String input, long sentinel, double fraction) {
        return sentinel == Long.MAX_VALUE && fraction == 0.125 ? input : "bad registers";
    }

    public static String failure() {
        throw new IllegalStateException("expected");
    }

    // Deliberately unbound: a successful early return cannot come from a JNI library.
    public static native String nativeIdentifier();

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        String direct = echo("input", Long.MAX_VALUE, 0.125);
        String reflected;
        try {
            reflected = (String) Probe.class.getMethod("echo", String.class, long.class,
                    double.class).invoke(null, "input", Long.MAX_VALUE, 0.125);
        } catch (ReflectiveOperationException error) {
            reflected = error.getClass().getSimpleName();
        }
        String recovery;
        try {
            recovery = failure();
        } catch (IllegalStateException expected) {
            recovery = "original exception";
        }
        String early;
        try {
            early = nativeIdentifier();
        } catch (UnsatisfiedLinkError expected) {
            early = "unbound";
        }
        TextView output = new TextView(this);
        output.setText("Direct: " + direct + "\nReflective: " + reflected
                + "\nException: " + recovery + "\nNative: " + early);
        setContentView(output);
    }
}
