"""
Data processing for big data operations.
"""

from typing import Any, List, Dict, Callable, Optional
import logging

logger = logging.getLogger(__name__)


class DataProcessor:
    """Handles large-scale data processing operations."""
    
    def __init__(self, batch_size: int = 1000):
        """
        Initialize data processor.
        
        Args:
            batch_size: Number of records to process per batch
        """
        self.batch_size = batch_size
        self.processed_count = 0
    
    def process_batch(
        self,
        data: List[Any],
        processor_func: Callable[[Any], Any]
    ) -> List[Any]:
        """
        Process data in batches.
        
        Args:
            data: Data to process
            processor_func: Function to apply to each record
            
        Returns:
            Processed data
        """
        results = []
        total = len(data)
        
        logger.info(f"Processing {total} records in batches of {self.batch_size}")
        
        for i in range(0, total, self.batch_size):
            batch = data[i:i + self.batch_size]
            batch_results = [processor_func(record) for record in batch]
            results.extend(batch_results)
            
            self.processed_count += len(batch)
            logger.debug(f"Processed batch {i//self.batch_size + 1}, total: {self.processed_count}/{total}")
        
        logger.info(f"Processing complete: {self.processed_count} records")
        return results
    
    def parallel_process(
        self,
        data: List[Any],
        processor_func: Callable[[Any], Any],
        num_workers: int = 4
    ) -> List[Any]:
        """
        Process data in parallel.
        
        Args:
            data: Data to process
            processor_func: Function to apply to each record
            num_workers: Number of parallel workers
            
        Returns:
            Processed data
        """
        logger.info(f"Parallel processing with {num_workers} workers")
        # In production, this would use multiprocessing or threading
        return self.process_batch(data, processor_func)
    
    def filter_data(self, data: List[Dict], condition: Callable[[Dict], bool]) -> List[Dict]:
        """
        Filter data based on condition.
        
        Args:
            data: Data to filter
            condition: Filter condition function
            
        Returns:
            Filtered data
        """
        filtered = [record for record in data if condition(record)]
        logger.info(f"Filtered {len(data)} records to {len(filtered)}")
        return filtered
    
    def aggregate_data(
        self,
        data: List[Dict],
        group_by: str,
        aggregations: Dict[str, str]
    ) -> Dict[str, Dict]:
        """
        Aggregate data by group.
        
        Args:
            data: Data to aggregate
            group_by: Field to group by
            aggregations: Dictionary of field -> aggregation type (sum, avg, count)
            
        Returns:
            Aggregated data
        """
        groups: Dict[str, List[Dict]] = {}
        
        # Group data
        for record in data:
            key = record.get(group_by)
            if key not in groups:
                groups[key] = []
            groups[key].append(record)
        
        # Aggregate each group
        results = {}
        for key, records in groups.items():
            results[key] = {}
            for field, agg_type in aggregations.items():
                values = [r.get(field, 0) for r in records]
                
                if agg_type == "sum":
                    results[key][field] = sum(values)
                elif agg_type == "avg":
                    results[key][field] = sum(values) / len(values) if values else 0
                elif agg_type == "count":
                    results[key][field] = len(values)
                elif agg_type == "min":
                    results[key][field] = min(values) if values else 0
                elif agg_type == "max":
                    results[key][field] = max(values) if values else 0
        
        logger.info(f"Aggregated data into {len(results)} groups")
        return results
    
    def deduplicate(self, data: List[Dict], key_field: str) -> List[Dict]:
        """
        Remove duplicate records.
        
        Args:
            data: Data to deduplicate
            key_field: Field to use as unique key
            
        Returns:
            Deduplicated data
        """
        seen = set()
        unique_data = []
        
        for record in data:
            key = record.get(key_field)
            if key not in seen:
                seen.add(key)
                unique_data.append(record)
        
        logger.info(f"Deduplicated {len(data)} to {len(unique_data)} records")
        return unique_data


# Module-level convenience function
_default_processor = DataProcessor()


def process_batch(data: List[Any], processor_func: Callable[[Any], Any]) -> List[Any]:
    """
    Process data in batches using default processor.
    
    Args:
        data: Data to process
        processor_func: Function to apply to each record
        
    Returns:
        Processed data
    """
    return _default_processor.process_batch(data, processor_func)
