// Export analyzed PE32 function boundaries for x86recomp to a NEW private CSV outside Git.
// Run after analysis: ExportFunctions.java /absolute/private/path/functions.csv
// This exports analysis results, not proof of complete function coverage.
// @category Spore

import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;

import java.io.BufferedWriter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.Locale;

public class ExportFunctions extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length != 1 || !Paths.get(args[0]).isAbsolute()) {
            throw new IllegalArgumentException("Pass one absolute output path outside every Git repository.");
        }
        if (currentProgram == null
                || currentProgram.getAddressFactory().getDefaultAddressSpace().getSize() != 32
                || !"x86".equals(currentProgram.getLanguage().getProcessor().toString())
                || !currentProgram.getExecutableFormat().contains("Portable Executable")) {
            throw new IllegalArgumentException("Analyze an x86 PE32 program first; preserve its original image base.");
        }
        // Resolve existing parents before checking containment, including symlinked directories.
        Path requested = Paths.get(args[0]).normalize();
        Path parent = requested.getParent().toRealPath();
        for (Path p = parent; p != null; p = p.getParent()) {
            if (Files.exists(p.resolve(".git"))) {
                throw new IllegalArgumentException("Generated game metadata must be stored outside Git.");
            }
        }
        Path output = parent.resolve(requested.getFileName());
        if (Files.exists(output)) {
            throw new IllegalArgumentException("Refusing to overwrite existing metadata: " + output);
        }
        Path temporary = Files.createTempFile(parent, ".functions-", ".csv.tmp");
        int count = 0;
        try {
            try (BufferedWriter writer = Files.newBufferedWriter(temporary, StandardCharsets.UTF_8)) {
                // The fourth column is intentional: recomp.py compares split(',')[2] to "false"
                // without stripping newlines. Three-column rows would mark every function as a thunk.
                writer.write("address,size,thunk,name\n");
                FunctionIterator functions = currentProgram.getFunctionManager().getFunctions(true);
                while (functions.hasNext()) {
                    monitor.checkCancelled();
                    Function function = functions.next();
                    if (function.isExternal()) continue;
                    long address = function.getEntryPoint().getOffset();
                    long size = function.getBody().getNumAddresses();
                    if (address < 0 || address > 0xffffffffL || size <= 0) {
                        throw new IllegalStateException("Invalid PE32 function extent at " + function.getEntryPoint());
                    }
                    String name = function.getName().replace(',', '_').replace('\n', '_').replace('\r', '_');
                    writer.write(String.format(Locale.ROOT, "%08x,%d,%s,%s%n",
                            address, size, Boolean.toString(function.isThunk()), name));
                    count++;
                }
            }
            monitor.checkCancelled();
            if (count == 0) throw new IllegalStateException("No functions found; finish analysis before export.");
            // No REPLACE_EXISTING: preserve another run's output if it appeared during analysis.
            Files.move(temporary, output);
            println("Exported " + count + " functions to " + output);
        } finally {
            Files.deleteIfExists(temporary);
        }
    }
}
