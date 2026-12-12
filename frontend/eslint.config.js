import tsParser from "@typescript-eslint/parser";
import ts from "@typescript-eslint/eslint-plugin";
import hooks from "eslint-plugin-react-hooks";
export default [{ files: ["src/**/*.{ts,tsx}", "tests/**/*.{ts,tsx}"], languageOptions: { parser: tsParser },
  plugins: { "@typescript-eslint": ts, "react-hooks": hooks },
  rules: { ...ts.configs.recommended.rules, "react-hooks/rules-of-hooks": "error", "react-hooks/exhaustive-deps": "warn" } }];
