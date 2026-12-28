package org.slf4j; // stub for testing only
public interface Logger { default void debug(String s, Object... a) {} default void warn(String s, Object... a) {} default boolean isDebugEnabled() { return false; } }
