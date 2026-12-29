package aiinsideout.m14_java_ai.l04_mcp_server;

import io.modelcontextprotocol.client.transport.ServerParameters;
import io.modelcontextprotocol.modern.McpSchema.CallToolResult;
import io.modelcontextprotocol.modern.McpSchema.Implementation;
import io.modelcontextprotocol.modern.client.McpClient;
import io.modelcontextprotocol.modern.client.McpSyncClient;
import io.modelcontextprotocol.modern.client.transport.StdioMcpClientTransport;
import java.io.File;
import java.net.URI;
import java.net.URLClassLoader;
import java.nio.file.Path;
import java.time.Duration;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/** The official SDK on the other side: it starts a server as a child process and calls a tool. */
public final class WithSdkClient {
  private WithSdkClient() {}

  /** The command that starts a class of this lesson in a JVM of its own. */
  static List<String> command(Class<?> main, String... arguments) {
    var command = new ArrayList<String>();
    command.add(Path.of(System.getProperty("java.home"), "bin", "java").toString());
    command.addAll(List.of("-cp", classPath(), main.getName()));
    command.addAll(List.of(arguments));
    return command;
  }

  /** Our own class path. Under Maven's {@code exec:java} it is in the class loader. */
  private static String classPath() {
    if (WithSdkClient.class.getClassLoader() instanceof URLClassLoader loader) {
      return Arrays.stream(loader.getURLs())
          .map(url -> Path.of(URI.create(url.toString())).toString())
          .collect(Collectors.joining(File.pathSeparator));
    }
    return System.getProperty("java.class.path");
  }

  // region: client
  static CallToolResult call(List<String> command, String tool, Map<String, Object> arguments, Duration patience) {
    var server =
        new ServerParameters.Builder(command.getFirst())
            .args(command.subList(1, command.size()))
            .build();
    try (var transport = StdioMcpClientTransport.builder(server).start()) {
      McpSyncClient client =
          McpClient.sync(transport)
              .clientInfo(Implementation.builder("lesson-client", "1.0.0").build())
              .callTimeout(patience)
              .build();
      return client.tool(tool).arguments(arguments).call();
    }
  }
  // endregion
}
