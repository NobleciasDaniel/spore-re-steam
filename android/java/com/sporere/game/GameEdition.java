package com.sporere.game;

import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InterruptedIOException;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

/** Exact binary identity, not an ownership check or a claim of Steam compatibility. */
final class GameEdition {
    // Must match config/editions.json and the native recompiler profile.
    static final String SUPPORTED_SHA256 = "dc04aee5a3debc3f1ad4c1a937460e99a29b9bd3bc285008be83615dd5e59a37";

    private GameEdition() {}

    static String sha256(File executable) throws IOException {
        if (!executable.isFile()) throw new IOException("Executable is not a regular file");
        final MessageDigest digest;
        try {
            digest = MessageDigest.getInstance("SHA-256");
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException("SHA-256 is unavailable", e);
        }
        try (FileInputStream input = new FileInputStream(executable)) {
            byte[] buffer = new byte[64 * 1024];
            for (;;) {
                if (Thread.currentThread().isInterrupted()) throw new InterruptedIOException("Verification cancelled");
                int length = input.read(buffer);
                if (length < 0) break;
                digest.update(buffer, 0, length);
            }
        }
        StringBuilder hex = new StringBuilder(64);
        for (byte value : digest.digest()) {
            hex.append(Character.forDigit((value >>> 4) & 15, 16));
            hex.append(Character.forDigit(value & 15, 16));
        }
        return hex.toString();
    }

    static boolean supported(String sha256) {
        return SUPPORTED_SHA256.equals(sha256);
    }
}
