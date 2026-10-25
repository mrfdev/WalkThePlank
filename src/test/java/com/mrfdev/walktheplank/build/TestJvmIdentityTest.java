package com.mrfdev.walktheplank.build;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.io.IOException;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;

final class TestJvmIdentityTest {
    @Test
    void testWorkerRunsOnTheSelectedInstalledJdk() throws IOException {
        String expectedHome = System.getProperty("oneMb.expectedTestJavaHome");
        if (expectedHome != null) {
            assertEquals(27, Runtime.version().feature());
            assertEquals("Oracle Corporation", System.getProperty("java.vendor"));
            assertEquals(Path.of(expectedHome).toRealPath(),
                    Path.of(System.getProperty("java.home")).toRealPath());
        } else {
            // Unconfigured non-macOS invocations retain the portable Java 25 fallback.
            assertEquals(25, Runtime.version().feature());
        }
        System.out.printf("Test worker JVM: %s; %s; %s%n",
                System.getProperty("java.home"), Runtime.version(),
                System.getProperty("java.vendor"));
    }
}
