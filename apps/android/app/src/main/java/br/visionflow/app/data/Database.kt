package br.visionflow.app.data

import android.content.Context
import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.Room
import androidx.room.RoomDatabase
import kotlinx.coroutines.flow.Flow

@Entity(tableName = "history")
data class HistoryEntry(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val plate: String,
    val format: String,
    val votes: Int,
    val meanConfidence: Double,
    val confirmedAtMillis: Long,
    val source: String, // "camera" | "demo-simulado"
)

enum class ListKind { ALLOWED, WATCH }

@Entity(tableName = "plate_lists")
data class PlateListEntry(
    @PrimaryKey val plate: String,
    val kind: String, // ListKind.name
    val note: String = "",
    val createdAtMillis: Long = System.currentTimeMillis(),
)

enum class QueueState { PENDING, DONE, FAILED }

@Entity(tableName = "lookup_queue")
data class LookupQueueEntry(
    @PrimaryKey(autoGenerate = true) val id: Long = 0,
    val plate: String,
    val state: String = QueueState.PENDING.name,
    val createdAtMillis: Long = System.currentTimeMillis(),
    val lastAttemptMillis: Long? = null,
    val resultSummary: String? = null,
)

@Dao
interface HistoryDao {
    @Query("SELECT * FROM history ORDER BY confirmedAtMillis DESC")
    fun observeAll(): Flow<List<HistoryEntry>>

    @Insert
    suspend fun insert(entry: HistoryEntry)

    @Query("DELETE FROM history")
    suspend fun deleteAll()

    @Query("SELECT * FROM history ORDER BY confirmedAtMillis DESC")
    suspend fun allOnce(): List<HistoryEntry>
}

@Dao
interface PlateListDao {
    @Query("SELECT * FROM plate_lists ORDER BY kind, plate")
    fun observeAll(): Flow<List<PlateListEntry>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun upsert(entry: PlateListEntry)

    @Query("DELETE FROM plate_lists WHERE plate = :plate")
    suspend fun delete(plate: String)

    @Query("SELECT * FROM plate_lists WHERE plate = :plate LIMIT 1")
    suspend fun find(plate: String): PlateListEntry?
}

@Dao
interface LookupQueueDao {
    @Query("SELECT * FROM lookup_queue ORDER BY createdAtMillis DESC")
    fun observeAll(): Flow<List<LookupQueueEntry>>

    @Insert
    suspend fun insert(entry: LookupQueueEntry): Long

    @Query("SELECT * FROM lookup_queue WHERE state = 'PENDING' ORDER BY createdAtMillis ASC")
    suspend fun pending(): List<LookupQueueEntry>

    @Query(
        "UPDATE lookup_queue SET state = :state, lastAttemptMillis = :at, " +
            "resultSummary = :summary WHERE id = :id"
    )
    suspend fun mark(id: Long, state: String, at: Long, summary: String?)

    @Query("DELETE FROM lookup_queue WHERE state != 'PENDING'")
    suspend fun clearFinished()
}

@Database(
    entities = [HistoryEntry::class, PlateListEntry::class, LookupQueueEntry::class],
    version = 1,
    exportSchema = false,
)
abstract class VisionFlowDatabase : RoomDatabase() {
    abstract fun history(): HistoryDao
    abstract fun plateLists(): PlateListDao
    abstract fun lookupQueue(): LookupQueueDao

    companion object {
        @Volatile private var instance: VisionFlowDatabase? = null

        fun get(context: Context): VisionFlowDatabase =
            instance ?: synchronized(this) {
                instance ?: Room.databaseBuilder(
                    context.applicationContext,
                    VisionFlowDatabase::class.java,
                    "visionflow.db",
                ).build().also { instance = it }
            }
    }
}
