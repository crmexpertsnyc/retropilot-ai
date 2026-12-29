/** A label from the server without the pictures in front of it. */
export const plain = (label: string) => label.replace(/^[\p{Extended_Pictographic}\uFE0F\u200D\s]+/u, '')
