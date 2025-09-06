#!/usr/bin/env python3
"""
RAG Preprocessor for VERICUT Documentation
Prepares scraped documentation for optimal use in RAG systems.
"""

import json
import re
from pathlib import Path
from typing import List, Dict, Optional
import logging
from dataclasses import dataclass, asdict
import hashlib

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class DocumentChunk:
    """Represents a chunk of documentation for RAG ingestion"""
    chunk_id: str
    document_id: str
    content: str
    metadata: Dict
    chunk_index: int
    total_chunks: int
    char_count: int
    word_count: int
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization"""
        return asdict(self)


class RAGPreprocessor:
    """Preprocessor for converting scraped docs to RAG-ready format"""
    
    def __init__(self, 
                 input_dir: str = "vericut_docs",
                 output_dir: str = "rag_output",
                 chunk_size: int = 1000,
                 chunk_overlap: int = 200):
        """
        Initialize the preprocessor.
        
        Args:
            input_dir: Directory containing scraped documents
            output_dir: Directory for RAG-ready output
            chunk_size: Target size for text chunks (in tokens/words)
            chunk_overlap: Overlap between chunks for context preservation
        """
        self.input_dir = Path(input_dir)
        self.output_dir = Path(output_dir)
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # Create output directory
        self.output_dir.mkdir(exist_ok=True)
    
    def clean_for_rag(self, text: str) -> str:
        """
        Additional cleaning specifically for RAG systems.
        
        Args:
            text: Raw text content
            
        Returns:
            Cleaned text optimized for RAG
        """
        # Remove multiple consecutive spaces
        text = re.sub(r'\s+', ' ', text)
        
        # Remove very short lines (likely navigation artifacts)
        lines = text.split('\n')
        lines = [line for line in lines if len(line.strip()) > 10]
        text = '\n'.join(lines)
        
        # Remove repeated punctuation
        text = re.sub(r'([.!?])\1+', r'\1', text)
        
        # Fix common OCR/parsing errors
        text = re.sub(r'(\w)- +(\w)', r'\1\2', text)  # Fix hyphenated words
        
        return text.strip()
    
    def smart_chunk_text(self, text: str, metadata: Dict) -> List[DocumentChunk]:
        """
        Intelligently chunk text for optimal RAG performance.
        
        Args:
            text: Text to chunk
            metadata: Document metadata
            
        Returns:
            List of DocumentChunk objects
        """
        # Clean the text first
        text = self.clean_for_rag(text)
        
        # Simple word-based chunking with overlap
        words = text.split()
        chunks = []
        
        doc_id = metadata.get('filename', 'unknown').replace('.txt', '')
        
        i = 0
        chunk_index = 0
        while i < len(words):
            # Calculate chunk boundaries
            chunk_end = min(i + self.chunk_size, len(words))
            chunk_words = words[i:chunk_end]
            chunk_text = ' '.join(chunk_words)
            
            # Create chunk ID
            chunk_hash = hashlib.md5(chunk_text.encode()).hexdigest()[:8]
            chunk_id = f"{doc_id}_{chunk_index}_{chunk_hash}"
            
            # Add contextual metadata
            chunk_metadata = metadata.copy()
            chunk_metadata['chunk_position'] = 'beginning' if i == 0 else ('end' if chunk_end >= len(words) else 'middle')
            
            # Create chunk object
            chunk = DocumentChunk(
                chunk_id=chunk_id,
                document_id=doc_id,
                content=chunk_text,
                metadata=chunk_metadata,
                chunk_index=chunk_index,
                total_chunks=0,  # Will be updated after all chunks are created
                char_count=len(chunk_text),
                word_count=len(chunk_words)
            )
            
            chunks.append(chunk)
            
            # Move forward with overlap
            i += self.chunk_size - self.chunk_overlap
            chunk_index += 1
        
        # Update total_chunks for all chunks
        total_chunks = len(chunks)
        for chunk in chunks:
            chunk.total_chunks = total_chunks
        
        return chunks
    
    def create_semantic_chunks(self, text: str, metadata: Dict) -> List[DocumentChunk]:
        """
        Create semantically meaningful chunks based on document structure.
        
        Args:
            text: Text to chunk
            metadata: Document metadata
            
        Returns:
            List of semantically coherent chunks
        """
        chunks = []
        doc_id = metadata.get('filename', 'unknown').replace('.txt', '')
        
        # Try to split by sections (common patterns in technical docs)
        section_patterns = [
            r'\n\n##\s+',  # Markdown headers
            r'\n\n\d+\.\s+',  # Numbered sections
            r'\n\n[A-Z][^.!?]*:\n',  # Section titles
            r'\n\n'  # Fallback to paragraphs
        ]
        
        sections = [text]
        for pattern in section_patterns:
            if re.search(pattern, text):
                sections = re.split(pattern, text)
                break
        
        # Process each section
        for idx, section in enumerate(sections):
            if not section.strip():
                continue
            
            section_text = self.clean_for_rag(section)
            
            # If section is too large, chunk it further
            if len(section_text.split()) > self.chunk_size:
                sub_chunks = self.smart_chunk_text(section_text, metadata)
                chunks.extend(sub_chunks)
            else:
                # Create a single chunk for this section
                chunk_hash = hashlib.md5(section_text.encode()).hexdigest()[:8]
                chunk_id = f"{doc_id}_sem_{idx}_{chunk_hash}"
                
                chunk_metadata = metadata.copy()
                chunk_metadata['chunk_type'] = 'semantic_section'
                
                chunk = DocumentChunk(
                    chunk_id=chunk_id,
                    document_id=doc_id,
                    content=section_text,
                    metadata=chunk_metadata,
                    chunk_index=idx,
                    total_chunks=len(sections),
                    char_count=len(section_text),
                    word_count=len(section_text.split())
                )
                chunks.append(chunk)
        
        return chunks
    
    def process_documents(self, use_semantic_chunking: bool = False):
        """
        Process all scraped documents into RAG-ready format.
        
        Args:
            use_semantic_chunking: Whether to use semantic chunking
        """
        logger.info("Processing documents for RAG...")
        
        # Get all text files
        text_files = list((self.input_dir / "clean_text").glob("*.txt"))
        
        if not text_files:
            logger.error(f"No text files found in {self.input_dir / 'clean_text'}")
            return
        
        all_chunks = []
        
        for text_file in text_files:
            logger.info(f"Processing {text_file.name}...")
            
            # Read text content
            with open(text_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Load metadata if available
            metadata_file = self.input_dir / "metadata" / f"{text_file.stem}.json"
            if metadata_file.exists():
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
            else:
                metadata = {'filename': text_file.name}
            
            # Create chunks
            if use_semantic_chunking:
                chunks = self.create_semantic_chunks(content, metadata)
            else:
                chunks = self.smart_chunk_text(content, metadata)
            
            all_chunks.extend(chunks)
        
        # Save chunks in various formats
        self.save_chunks(all_chunks)
        
        logger.info(f"Processed {len(text_files)} documents into {len(all_chunks)} chunks")
    
    def save_chunks(self, chunks: List[DocumentChunk]):
        """
        Save chunks in multiple formats for different RAG systems.
        
        Args:
            chunks: List of document chunks
        """
        # JSONL format (for vector databases)
        jsonl_path = self.output_dir / "chunks.jsonl"
        with open(jsonl_path, 'w', encoding='utf-8') as f:
            for chunk in chunks:
                f.write(json.dumps(chunk.to_dict()) + '\n')
        
        # JSON array format
        json_path = self.output_dir / "chunks.json"
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump([chunk.to_dict() for chunk in chunks], f, indent=2)
        
        # Create a simple CSV for quick inspection
        csv_path = self.output_dir / "chunks_summary.csv"
        with open(csv_path, 'w', encoding='utf-8') as f:
            f.write("chunk_id,document_id,word_count,chunk_index,total_chunks\n")
            for chunk in chunks:
                f.write(f"{chunk.chunk_id},{chunk.document_id},{chunk.word_count},"
                       f"{chunk.chunk_index},{chunk.total_chunks}\n")
        
        # Create metadata summary
        self.create_metadata_summary(chunks)
        
        logger.info(f"Saved chunks to {self.output_dir}")
    
    def create_metadata_summary(self, chunks: List[DocumentChunk]):
        """
        Create a summary of the processed chunks for analysis.
        
        Args:
            chunks: List of document chunks
        """
        summary = {
            'total_chunks': len(chunks),
            'total_documents': len(set(c.document_id for c in chunks)),
            'avg_chunk_size': sum(c.word_count for c in chunks) / len(chunks) if chunks else 0,
            'min_chunk_size': min(c.word_count for c in chunks) if chunks else 0,
            'max_chunk_size': max(c.word_count for c in chunks) if chunks else 0,
            'total_words': sum(c.word_count for c in chunks),
            'total_chars': sum(c.char_count for c in chunks)
        }
        
        summary_path = self.output_dir / "processing_summary.json"
        with open(summary_path, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2)
        
        logger.info("Processing Summary:")
        for key, value in summary.items():
            logger.info(f"  {key}: {value:,.0f}" if isinstance(value, (int, float)) else f"  {key}: {value}")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Preprocess VERICUT docs for RAG")
    parser.add_argument('--input-dir', 
                       default="vericut_docs",
                       help="Directory containing scraped documents")
    parser.add_argument('--output-dir', 
                       default="rag_output",
                       help="Output directory for RAG-ready chunks")
    parser.add_argument('--chunk-size', 
                       type=int,
                       default=1000,
                       help="Target chunk size in words")
    parser.add_argument('--chunk-overlap', 
                       type=int,
                       default=200,
                       help="Overlap between chunks")
    parser.add_argument('--semantic', 
                       action='store_true',
                       help="Use semantic chunking based on document structure")
    
    args = parser.parse_args()
    
    preprocessor = RAGPreprocessor(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap
    )
    
    preprocessor.process_documents(use_semantic_chunking=args.semantic)


if __name__ == "__main__":
    main()