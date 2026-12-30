// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// The first letters of a verse: a help for the memory between reading it and saying it.

/** The first sign of a word with its accents, and the rest of the word. */
const WORD = /([\p{L}\p{N}]\p{M}*)[\p{L}\p{N}\p{M}'\u2018\u2019\u02bc]*/gu;

/** "F G s l t w" for "For God so loved the world". A script with no spaces between words, such as Chinese or Thai, gets
 * the first sign after each space and each punctuation mark. */
export const getFirstLetters = (words: string): string => words.replace(WORD, "$1");
