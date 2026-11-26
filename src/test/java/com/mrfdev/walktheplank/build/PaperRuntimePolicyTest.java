package com.mrfdev.walktheplank.build;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.OptionalInt;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

final class PaperRuntimePolicyTest {
    @Test
    void acceptsBuild263AndNewerOnPaper263() {
        PaperRuntimePolicy.Verification exact =
                verify("26.3", OptionalInt.of(263));
        PaperRuntimePolicy.Verification newer =
                verify("26.3", OptionalInt.of(264));

        assertTrue(exact.supported());
        assertTrue(newer.supported());
        assertEquals("Paper 26.3 build 263 or newer", exact.targetLabel());
        assertEquals("Paper 26.3 build 263", exact.runtimeLabel());
    }

    @Test
    void rejectsBuildsBeforeTheStableFloor() {
        PaperRuntimePolicy.Verification oldBuild =
                verify("26.3", OptionalInt.of(262));

        assertFalse(oldBuild.supported());
        assertEquals(
                PaperRuntimePolicy.Decision.BUILD_TOO_OLD,
                oldBuild.decision());
    }

    @ParameterizedTest
    @ValueSource(strings = {"26.2", "26.1.2", "1.21.11", "26.4", "26.3-pre1"})
    void rejectsEveryDifferentMinecraftLineEvenWithAHigherBuild(String minecraft) {
        PaperRuntimePolicy.Verification mismatch = verify(minecraft, OptionalInt.of(999));
        assertFalse(mismatch.supported());
        assertEquals(
                PaperRuntimePolicy.Decision.MINECRAFT_VERSION_MISMATCH,
                mismatch.decision());
    }

    @Test
    void failsClosedWhenThePaperBuildNumberIsUnavailable() {
        PaperRuntimePolicy.Verification unknown =
                verify("26.3", OptionalInt.empty());

        assertFalse(unknown.supported());
        assertEquals(
                PaperRuntimePolicy.Decision.BUILD_NUMBER_UNAVAILABLE,
                unknown.decision());
        assertTrue(unknown.failureMessage().contains("build unknown"));
    }

    private static PaperRuntimePolicy.Verification verify(
            String runtimeMinecraft,
            OptionalInt runtimeBuild) {
        return PaperRuntimePolicy.evaluate(
                "26.3",
                263,
                "Paper",
                runtimeMinecraft,
                runtimeBuild);
    }
}
