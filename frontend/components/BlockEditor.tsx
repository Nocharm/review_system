"use client";

import { useEditor, EditorContent } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import { useEffect } from "react";

interface Props {
  initialHtml: string;
  editable: boolean;
  onSave: (html: string) => Promise<void>;
}

export function BlockEditor({ initialHtml, editable, onSave }: Props) {
  const editor = useEditor({
    extensions: [
      StarterKit.configure({
        heading: false,
        blockquote: false,
        code: false,
        codeBlock: false,
        strike: false,
        horizontalRule: false,
      }),
    ],
    content: initialHtml || "<p></p>",
    editable,
    immediatelyRender: false,
    editorProps: {
      attributes: {
        class:
          "prose prose-sm min-h-[3rem] max-w-none rounded border border-gray-200 px-3 py-2 focus:outline-none focus:border-blue-500",
      },
    },
    onBlur: ({ editor }) => {
      void onSave(editor.getHTML());
    },
  });

  useEffect(() => {
    if (editor && initialHtml !== editor.getHTML()) {
      editor.commands.setContent(initialHtml || "<p></p>", false);
    }
  }, [editor, initialHtml]);

  useEffect(() => {
    if (editor) editor.setEditable(editable);
  }, [editor, editable]);

  return <EditorContent editor={editor} />;
}
