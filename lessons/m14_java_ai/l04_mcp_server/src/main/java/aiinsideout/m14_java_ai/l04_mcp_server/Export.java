package aiinsideout.m14_java_ai.l04_mcp_server;

import aiinsideout.common.DataExport;
import java.io.BufferedReader;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.PrintStream;
import java.io.StringReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.logging.Handler;
import java.util.logging.LogRecord;
import java.util.logging.Logger;

/**
 * Records what the server writes for every message, once per way of printing inside a tool.
 *
 * <p>Writes web/public/data/m14_java_ai/l04_mcp_server/console.json. Running it twice gives
 * identical files.
 */
public final class Export {
  static final String LESSON_ID = "m14_java_ai/l04_mcp_server";
  static final List<String> MODES = List.of("guarded", "println", "print");

  private static final Logger SERVER_LOG = Logger.getLogger(McpServer.class.getName());

  /** The text on the connection and the text in the log after one message. */
  record Written(String wire, String log) {}

  private Export() {}

  /** Runs the chatty server on one line in this JVM, with standard output replaced by memory. */
  static Written record(String mode, String line) throws IOException {
    var wire = new ByteArrayOutputStream();
    var log = new ByteArrayOutputStream();
    var out = new PrintStream(wire, true, StandardCharsets.UTF_8);
    Handler exceptions = logTo(new PrintStream(log, true, StandardCharsets.UTF_8));
    SERVER_LOG.addHandler(exceptions);
    SERVER_LOG.setUseParentHandlers(false);
    PrintStream before = System.out;
    System.setOut(
        mode.equals("guarded") ? new PrintStream(log, true, StandardCharsets.UTF_8) : out);
    try {
      ChattyMain.server(mode).serve(new BufferedReader(new StringReader(line)), out);
    } finally {
      System.setOut(before);
      SERVER_LOG.setUseParentHandlers(true);
      SERVER_LOG.removeHandler(exceptions);
    }
    return new Written(
        wire.toString(StandardCharsets.UTF_8), log.toString(StandardCharsets.UTF_8));
  }

  /** Writes what the server logs without the time and the stack trace, which differ per run. */
  private static Handler logTo(PrintStream log) {
    return new Handler() {
      @Override
      public void publish(LogRecord entry) {
        Throwable cause = entry.getThrown().getCause();
        log.print(entry.getLevel().getName() + ": " + entry.getMessage() + ": " + cause + "\n");
      }

      @Override
      public void flush() {}

      @Override
      public void close() {}
    };
  }

  static Map<String, Object> build() throws IOException {
    List<Object> messages = new ArrayList<>();
    for (Messages.Message message : Messages.all()) {
      Map<String, Object> modes = new LinkedHashMap<>();
      for (String mode : MODES) {
        modes.put(mode, record(mode, message.line()));
      }
      Map<String, Object> entry = new LinkedHashMap<>();
      entry.put("name", message.name());
      entry.put("line", message.line());
      entry.put("written", modes);
      messages.add(entry);
    }
    Map<String, Object> data = new LinkedHashMap<>();
    data.put("tools", new JavaTools(new AuctionHouse()).describeAll());
    data.put("messages", messages);
    return data;
  }

  public static void main(String[] args) throws IOException {
    System.out.println(
        "wrote " + DataExport.writeJson(LESSON_ID, "console", build(), 0, Export.class));
  }
}
