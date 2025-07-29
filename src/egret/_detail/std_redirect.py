# SPDX-FileCopyrightText: 2025-present Pascal Palenda <ppa@akustik.rwth-aachen.de>
#
# SPDX-License-Identifier: Apache-2.0
"""This module provides a context manager to capture C output"""

import ctypes
import io
import os
import queue
import sys
import threading
import traceback


class CaptureOutput:
    """
    Context manager to capture standard output and error streams from C output like in Blender.

    It uses pipes to redirect the output and allows reading the captured lines.

    This is taken from this Blender stack exchange answer:
    https://blender.stackexchange.com/questions/316014/silencing-blender-output-using-python
    """

    _std_output_name: str

    def __init__(self, *, is_dummy=False, use_set_other=True):
        self.lines = queue.Queue()
        self.is_dummy = is_dummy
        self.use_set_other = use_set_other

    def __enter__(self):
        """Redirect C standard streams."""

        if self.is_dummy:
            return self

        self.flush()

        std_output: io.TextIOWrapper = getattr(sys, self._std_output_name)

        self.prev_std_output = std_output

        self.file_descriptor = std_output.fileno()

        self.file_descriptor_copy = os.dup(self.file_descriptor)

        self.pipe_read_fileno, self.pipe_write_fileno = os.pipe()

        self.pipe_reading = threading.Thread(target=self.read_pipe)
        self.read_pipe_textwrapper = os.fdopen(self.pipe_read_fileno, encoding="utf-8")
        self.pipe_reading.start()

        os.dup2(self.pipe_write_fileno, self.file_descriptor)
        self.write_pipe_textwrapper = os.fdopen(self.pipe_write_fileno, "w", encoding="utf-8")
        setattr(sys, self._std_output_name, self.write_pipe_textwrapper)

        if self.use_set_other:
            self.set_other(self.prev_std_output, self.write_pipe_textwrapper)

        return self

    def __exit__(self, exc_type, exc_value, _traceback):
        """Restore C standard streams."""

        if self.is_dummy:
            return

        ctypes_flush_error, sys_flush_error = self.flush()

        os.dup2(self.file_descriptor_copy, self.file_descriptor)

        if self.do_need_recreate_windows_output():
            prev_std_output = self.copy_text_io_wrapper(self.file_descriptor, self.prev_std_output)
        else:
            prev_std_output = self.prev_std_output

        setattr(sys, self._std_output_name, prev_std_output)
        if self.use_set_other:
            self.set_other(self.write_pipe_textwrapper, prev_std_output)

        self.write_pipe_textwrapper.close()
        self.pipe_reading.join()
        self.read_pipe_textwrapper.close()

        if ctypes_flush_error is not None:
            print(ctypes_flush_error, file=sys.stderr)  # noqa: T201

        if sys_flush_error is not None:
            print(sys_flush_error, file=sys.stderr)  # noqa: T201

        os.close(self.file_descriptor_copy)

    def flush(self):
        """
        Flush the C standard output and error streams.

        Theoretically `PYTHONUNBUFFERED=1` as an environment variable can be used instead.

        Use `flush=True` for time critical prints.
        """

        try:
            lib = ctypes.CDLL("api-ms-win-crt-stdio-l1-1-0.dll") if os.name == "nt" else ctypes.CDLL("libc.so.6")

            lib.fflush(None)

        except Exception:  # noqa: BLE001
            ctypes_flush_error = traceback.format_exc()
        else:
            ctypes_flush_error = None

        try:
            getattr(sys, self._std_output_name).flush()
        except Exception:  # noqa: BLE001
            sys_flush_error = traceback.format_exc()
        else:
            sys_flush_error = None

        return ctypes_flush_error, sys_flush_error

    def read_pipe(self):
        """Read the pipe and put lines into the queue."""
        for line in self.read_pipe_textwrapper:
            self.lines.put_nowait(line)

    def copy_text_io_wrapper(self, fd: int, prev: io.TextIOWrapper):
        """
        Copy the TextIOWrapper to a new one with the same encoding and errors.

        The reason for this is detailed in [`do_need_recreate_windows_output`][pynamic.blender_redirect.CaptureOutput.do_need_recreate_windows_output].

        Args:
            fd: File descriptor to copy.
            prev: Previous TextIOWrapper to copy from.
        """
        return io.TextIOWrapper(
            os.fdopen(fd, "wb", -1 if hasattr(prev.buffer, "raw") else 0),
            prev.encoding,
            prev.errors,
            prev.newlines,  # type: ignore
            prev.line_buffering,
        )

    def do_need_recreate_windows_output(self):
        """
        Check if we need to recreate the Windows console output.

        The details are in the following issue and in the stack exchange answer:

        - [https://blender.stackexchange.com/questions/316014/silencing-blender-output-using-python](https://blender.stackexchange.com/questions/316014/silencing-blender-output-using-python)
        - bpo-30555: Fix WindowsConsoleIO errors in the presence of fd redirection
        - [https://github.com/python/cpython/pull/1927](https://github.com/python/cpython/pull/1927)
        - [https://docs.python.org/3.10/whatsnew/changelog.html#id150](https://docs.python.org/3.10/whatsnew/changelog.html#id150)
        """

        if os.name != "nt":
            return False

        current_python_version = (sys.version_info.major, sys.version_info.minor)

        if current_python_version >= (3, 10):
            return False

        if current_python_version < (3, 6):
            return False

        if not hasattr(self.prev_std_output, "buffer"):
            return False

        if hasattr(self.prev_std_output.buffer, "raw"):
            buffer = self.prev_std_output.buffer.raw
        else:
            buffer = self.prev_std_output.buffer

        if not isinstance(buffer, io._WindowsConsoleIO):  # noqa: SLF001
            return False

        return True

    def set_other(self, prev_output, output):
        """
        Replace other output targets.

        Note:
            Patch this function if needed.

        Args:
            prev_output: Previous output to replace.
            output: New output to set.
        """

        import logging

        for logger in logging.root.manager.loggerDict.values():
            for handler in getattr(logger, "handlers", ()):
                if hasattr(handler, "stream") and handler.stream is prev_output:
                    handler.stream = output


class CaptureStdout(CaptureOutput):
    """
    Context manager to capture standard output stream from C output like in blender.
    """

    _std_output_name = "stdout"


class CaptureStderr(CaptureOutput):
    """
    Context manager to capture standard error stream from C output like in blender.
    """

    _std_output_name = "stderr"
