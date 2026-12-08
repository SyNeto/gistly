import pytest
import json
from pathlib import Path
from click.testing import CliRunner
from unittest.mock import patch, Mock

from gist_manager.cli import main, quick_command, create, from_dir, config, update, delete, list_command


class TestCreateCommand:
    """Test cases for 'gist create' command"""
    
    def test_create_command_basic(self, sample_python_file):
        """Test basic create command with single file"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.create_gist.return_value = {
                "id": "test123",
                "html_url": "https://gist.github.com/test123",
                "description": "Test gist"
            }
            
            result = runner.invoke(create, [str(sample_python_file)])
            
            assert result.exit_code == 0
            assert "https://gist.github.com/test123" in result.output
            assert mock_manager.create_gist.called
    
    def test_create_command_multiple_files(self, sample_python_file, sample_markdown_file):
        """Test create command with multiple files"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager._read_files_from_paths.return_value = {
                "test.py": "print('hello')",
                "README.md": "# Test"
            }
            mock_manager.create_gist.return_value = {
                "id": "test123",
                "html_url": "https://gist.github.com/test123"
            }
            
            result = runner.invoke(create, [
                str(sample_python_file),
                str(sample_markdown_file),
                "--description", "Multiple files test"
            ])
            
            assert result.exit_code == 0
            
            # Verify create_gist was called with correct parameters
            args, kwargs = mock_manager.create_gist.call_args
            assert kwargs["description"] == "Multiple files test"
            assert "test.py" in kwargs["files"]
            assert "README.md" in kwargs["files"]
    
    def test_create_command_public_flag(self, sample_python_file):
        """Test create command with --public flag"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.create_gist.return_value = {"html_url": "https://gist.github.com/test123"}
            
            result = runner.invoke(create, [str(sample_python_file), "--public"])
            
            assert result.exit_code == 0
            
            args, kwargs = mock_manager.create_gist.call_args
            assert kwargs["public"] is True
    
    def test_create_command_json_output(self, sample_python_file):
        """Test create command with JSON output format"""
        runner = CliRunner()
        
        mock_response = {
            "id": "test123",
            "html_url": "https://gist.github.com/test123",
            "description": "Test gist"
        }
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.create_gist.return_value = mock_response
            
            result = runner.invoke(create, [str(sample_python_file), "--output", "json"])
            
            assert result.exit_code == 0
            
            # Parse output as JSON
            output_data = json.loads(result.output)
            assert output_data["id"] == "test123"
            assert output_data["html_url"] == "https://gist.github.com/test123"
    
    def test_create_command_nonexistent_file(self):
        """Test create command with nonexistent file"""
        runner = CliRunner()
        
        result = runner.invoke(create, ["/nonexistent/file.py"])
        
        assert result.exit_code != 0
        assert ("not found" in result.output.lower() or 
                "does not exist" in result.output.lower())
    
    def test_create_command_no_files(self):
        """Test create command with no files specified"""
        runner = CliRunner()
        
        result = runner.invoke(create, [])
        
        assert result.exit_code != 0
        assert "files" in result.output.lower()
    
    def test_create_command_handles_api_errors(self, sample_python_file):
        """Test create command handles API errors gracefully"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.create_gist.side_effect = Exception("Authentication failed")
            
            result = runner.invoke(create, [str(sample_python_file)])
            
            assert result.exit_code != 0
            assert "Authentication failed" in result.output


class TestFromDirCommand:
    """Test cases for 'gist from-dir' command"""
    
    def test_from_dir_command_basic(self, sample_directory_with_files):
        """Test basic from-dir command"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.create_from_directory.return_value = {
                "html_url": "https://gist.github.com/test123"
            }
            
            result = runner.invoke(from_dir, [
                str(sample_directory_with_files),
                "--patterns", "*.py"
            ])
            
            assert result.exit_code == 0
            assert "https://gist.github.com/test123" in result.output
            assert mock_manager.create_from_directory.called
    
    def test_from_dir_command_multiple_patterns(self, sample_directory_with_files):
        """Test from-dir command with multiple patterns"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.create_from_directory.return_value = {
                "html_url": "https://gist.github.com/test123"
            }
            
            result = runner.invoke(from_dir, [
                str(sample_directory_with_files),
                "--patterns", "*.py",
                "--patterns", "*.md",
                "--description", "Multiple patterns test"
            ])
            
            assert result.exit_code == 0
            
            args, kwargs = mock_manager.create_from_directory.call_args
            assert kwargs["patterns"] == ["*.py", "*.md"]
            assert kwargs["description"] == "Multiple patterns test"
    
    def test_from_dir_command_current_directory(self):
        """Test from-dir command with current directory"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.create_from_directory.return_value = {
                "html_url": "https://gist.github.com/test123"
            }
            
            result = runner.invoke(from_dir, ["--patterns", "*.py"])
            
            assert result.exit_code == 0
            
            args, kwargs = mock_manager.create_from_directory.call_args
            # Should use current directory if none specified
            assert str(kwargs["directory"]) == "."
    
    def test_from_dir_command_no_patterns(self, sample_directory_with_files):
        """Test from-dir command with no patterns specified"""
        runner = CliRunner()
        
        result = runner.invoke(from_dir, [str(sample_directory_with_files)])
        
        assert result.exit_code != 0
        assert "patterns" in result.output.lower()


class TestQuickCommand:
    """Test cases for 'quick-gist' command"""
    
    def test_quick_command_stdin_input(self):
        """Test quick-gist command with stdin input"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.quick_gist") as mock_quick_gist:
            mock_quick_gist.return_value = "https://gist.github.com/test123"
            
            result = runner.invoke(quick_command, input="print('hello from stdin')")
            
            assert result.exit_code == 0
            assert "https://gist.github.com/test123" in result.output
            
            # Verify quick_gist was called with correct content
            mock_quick_gist.assert_called_once_with(
                content="print('hello from stdin')",
                filename="snippet.txt"
            )
    
    def test_quick_command_custom_filename(self):
        """Test quick-gist command with custom filename"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.quick_gist") as mock_quick_gist:
            mock_quick_gist.return_value = "https://gist.github.com/test123"
            
            result = runner.invoke(quick_command, [
                "--filename", "custom.py"
            ], input="def hello(): pass")
            
            assert result.exit_code == 0
            
            args, kwargs = mock_quick_gist.call_args
            assert kwargs["filename"] == "custom.py"
    
    def test_quick_command_custom_description(self):
        """Test quick-gist command with custom description"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.create_gist.return_value = {"html_url": "https://gist.github.com/test123"}
            
            result = runner.invoke(quick_command, [
                "--description", "Custom description"
            ], input="test content")
            
            assert result.exit_code == 0
            
            args, kwargs = mock_manager.create_gist.call_args
            assert kwargs["description"] == "Custom description"
    
    def test_quick_command_no_stdin(self):
        """Test quick-gist command with no stdin input"""
        runner = CliRunner()
        
        result = runner.invoke(quick_command, input="")
        
        assert result.exit_code != 0
        assert "content" in result.output.lower() or "empty" in result.output.lower()


class TestMainCommand:
    """Test cases for main CLI group"""
    
    def test_main_help(self):
        """Test main command help"""
        runner = CliRunner()
        
        result = runner.invoke(main, ["--help"])
        
        assert result.exit_code == 0
        assert "gist" in result.output.lower()
        assert "create" in result.output
        assert "from-dir" in result.output
    
    def test_create_subcommand_help(self):
        """Test create subcommand help"""
        runner = CliRunner()
        
        result = runner.invoke(main, ["create", "--help"])
        
        assert result.exit_code == 0
        assert "description" in result.output
        assert "public" in result.output
        assert "output" in result.output


class TestConfigCommand:
    """Test cases for 'gist config' command"""
    
    def test_config_command_help(self):
        """Test config command help"""
        runner = CliRunner()
        
        result = runner.invoke(config, ["--help"])
        
        assert result.exit_code == 0
        assert "Configure GitHub token" in result.output
        assert "--reset" in result.output
    
    def test_config_existing_config(self):
        """Test config command when config already exists"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.has_config", return_value=True), \
             patch("gist_manager.cli.get_config_path") as mock_path, \
             patch("gist_manager.cli._validate_github_token", return_value=True), \
             patch("gist_manager.config.get_github_token", return_value="test_token"):
            
            mock_path.return_value = "/home/test/.gist-manager/config.json"
            
            result = runner.invoke(config, input="n\n")
            
            assert result.exit_code == 0
            assert "Configuration already exists" in result.output
            assert "Token is valid" in result.output
    
    def test_config_new_setup_cancelled(self):
        """Test config command when user cancels setup"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.has_config", return_value=False), \
             patch("gist_manager.cli._interactive_token_setup", side_effect=KeyboardInterrupt):
            
            result = runner.invoke(config)
            
            assert result.exit_code == 1
            assert "cancelled by user" in result.output


class TestUpdateCommand:
    """Test cases for gist update CLI command"""
    
    def test_update_command_basic_success(self, tmp_path, existing_gist_fixture, updated_gist_fixture):
        """Test basic update command with individual files"""
        runner = CliRunner()
        
        # Create test file
        test_file = tmp_path / "main.py"
        test_file.write_text("def main():\n    print('Updated content')")
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.get_gist.return_value = existing_gist_fixture
            mock_manager._read_files_from_paths.return_value = {"main.py": "def main():\n    print('Updated content')"}
            mock_manager.update_gist.return_value = updated_gist_fixture
            
            result = runner.invoke(update, [
                "abc123def456", 
                str(test_file), 
                "--description", "Updated version",
                "--force"  # Skip confirmation
            ])
            
            assert result.exit_code == 0
            assert "✅ Gist updated successfully!" in result.output
            assert "abc123def456" in result.output
            
            # Verify the manager was called correctly
            mock_manager.update_gist.assert_called_once()
    
    def test_update_command_with_url(self, tmp_path, existing_gist_fixture, updated_gist_fixture):
        """Test update command with full gist URL"""
        runner = CliRunner()
        
        test_file = tmp_path / "main.py" 
        test_file.write_text("updated content")
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.get_gist.return_value = existing_gist_fixture
            mock_manager._read_files_from_paths.return_value = {"main.py": "updated content"}
            mock_manager.update_gist.return_value = updated_gist_fixture
            
            result = runner.invoke(update, [
                "https://gist.github.com/testuser/abc123def456",
                str(test_file),
                "--force"
            ])
            
            assert result.exit_code == 0
            assert "✅ Gist updated successfully!" in result.output
    
    def test_update_command_from_directory(self, tmp_path, existing_gist_fixture, updated_gist_fixture):
        """Test update command from directory with patterns"""
        runner = CliRunner()
        
        # Create test files
        (tmp_path / "main.py").write_text("updated main")
        (tmp_path / "utils.py").write_text("new utils")
        (tmp_path / "README.md").write_text("# Updated README") 
        (tmp_path / "ignored.txt").write_text("should be ignored")
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.update_from_directory.return_value = updated_gist_fixture
            
            result = runner.invoke(update, [
                "abc123def456",
                "--from-dir", str(tmp_path),
                "--patterns", "*.py",
                "--patterns", "*.md",
                "--description", "Directory update",
                "--force"
            ])
            
            assert result.exit_code == 0
            assert "✅ Gist updated successfully!" in result.output
            
            # Verify manager was called correctly
            mock_manager.update_from_directory.assert_called_once_with(
                gist_id="abc123def456",
                directory=str(tmp_path),
                patterns=["*.py", "*.md"],
                description="Directory update",
                sync=False
            )
    
    def test_update_command_sync_mode(self, tmp_path, existing_gist_fixture, updated_gist_fixture):
        """Test update command with sync mode"""
        runner = CliRunner()
        
        (tmp_path / "main.py").write_text("updated main")
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.update_from_directory.return_value = updated_gist_fixture
            
            result = runner.invoke(update, [
                "abc123def456",
                "--from-dir", str(tmp_path),
                "--patterns", "*.py",
                "--sync",
                "--force"
            ])
            
            assert result.exit_code == 0
            
            # Verify sync=True was passed
            mock_manager.update_from_directory.assert_called_once()
            call_args = mock_manager.update_from_directory.call_args
            assert call_args[1]['sync'] is True
    
    def test_update_command_dry_run_individual_files(self, tmp_path, existing_gist_fixture):
        """Test update command dry run with individual files"""
        runner = CliRunner()
        
        test_file = tmp_path / "main.py"
        test_file.write_text("def main():\n    print('Updated content')")
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.get_gist.return_value = existing_gist_fixture
            mock_manager._read_files_from_paths.return_value = {
                "main.py": "def main():\n    print('Updated content')"
            }
            
            result = runner.invoke(update, [
                "abc123def456",
                str(test_file),
                "--dry-run"
            ])
            
            assert result.exit_code == 0
            assert "🔍 Dry run complete - no changes made" in result.output
            assert "📝 main.py (modified)" in result.output
            
            # Verify no update was actually performed
            mock_manager.update_gist.assert_not_called()
    
    def test_update_command_dry_run_directory(self, tmp_path, existing_gist_fixture):
        """Test update command dry run from directory"""
        runner = CliRunner()
        
        # Create files
        (tmp_path / "main.py").write_text("updated main")
        (tmp_path / "new_file.py").write_text("new content")
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.get_gist.return_value = existing_gist_fixture
            mock_manager._read_files_from_paths.return_value = {
                "main.py": "updated main",
                "new_file.py": "new content"
            }
            
            result = runner.invoke(update, [
                "abc123def456",
                "--from-dir", str(tmp_path),
                "--patterns", "*.py",
                "--dry-run"
            ])
            
            assert result.exit_code == 0
            assert "🔍 Dry run complete - no changes made" in result.output
            assert "📝 main.py (modified)" in result.output
            assert "➕ new_file.py (new file)" in result.output
    
    def test_update_command_add_remove_operations(self, tmp_path, existing_gist_fixture, updated_gist_fixture):
        """Test update command with explicit --add and --remove operations"""
        runner = CliRunner()
        
        new_file = tmp_path / "new_utils.py"
        new_file.write_text("def new_util(): pass")
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.get_gist.return_value = existing_gist_fixture
            mock_manager._read_files_from_paths.return_value = {"new_utils.py": "def new_util(): pass"}
            mock_manager.update_gist.return_value = updated_gist_fixture
            
            result = runner.invoke(update, [
                "abc123def456",
                "--add", str(new_file),
                "--remove", "README.md",
                "--force"
            ])
            
            assert result.exit_code == 0
            assert "✅ Gist updated successfully!" in result.output
            
            # Verify correct parameters were passed
            call_args = mock_manager.update_gist.call_args
            assert "new_utils.py" in call_args[1]['files']
            assert "README.md" in call_args[1]['files_to_remove']
    
    def test_update_command_json_output(self, tmp_path, existing_gist_fixture, updated_gist_fixture):
        """Test update command with JSON output"""
        runner = CliRunner()
        
        test_file = tmp_path / "main.py"
        test_file.write_text("updated content")
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.get_gist.return_value = existing_gist_fixture
            mock_manager._read_files_from_paths.return_value = {"main.py": "updated content"}
            mock_manager.update_gist.return_value = updated_gist_fixture
            
            result = runner.invoke(update, [
                "abc123def456",
                str(test_file),
                "--output", "json",
                "--force"
            ])
            
            assert result.exit_code == 0
            # Should contain JSON output
            import json
            output_data = json.loads(result.output)
            assert output_data["id"] == "abc123def456"
    
    def test_update_command_validation_errors(self, tmp_path):
        """Test update command input validation"""
        runner = CliRunner()
        
        # Create a dummy file
        dummy_file = tmp_path / "file.py"
        dummy_file.write_text("test")
        dummy_dir = tmp_path / "some_dir"
        dummy_dir.mkdir()
        
        # Test: both files and --from-dir
        result = runner.invoke(update, [
            "abc123def456", 
            str(dummy_file),
            "--from-dir", str(dummy_dir)
        ])
        assert result.exit_code == 1
        assert "Cannot use both individual files and --from-dir" in result.output
        
        # Test: --from-dir without --patterns
        result = runner.invoke(update, [
            "abc123def456",
            "--from-dir", str(dummy_dir)
        ])
        assert result.exit_code == 1
        assert "--patterns is required when using --from-dir" in result.output
        
        # Test: --sync without --from-dir
        result = runner.invoke(update, [
            "abc123def456",
            str(dummy_file), 
            "--sync"
        ])
        assert result.exit_code == 1
        assert "--sync can only be used with --from-dir" in result.output
    
    def test_update_command_no_changes_error(self, tmp_path, existing_gist_fixture):
        """Test update command when no changes are provided"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.get_gist.return_value = existing_gist_fixture
            
            result = runner.invoke(update, [
                "abc123def456",
                "--force"
            ])
            
            assert result.exit_code == 1
            assert "Nothing to update" in result.output
    
    def test_update_command_api_error_handling(self, tmp_path, existing_gist_fixture):
        """Test update command handles API errors gracefully"""
        runner = CliRunner()
        
        test_file = tmp_path / "main.py"
        test_file.write_text("updated content")
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.update_gist.side_effect = Exception("Gist not found: abc123def456")
            
            result = runner.invoke(update, [
                "abc123def456",
                str(test_file),
                "--force"
            ])
            
            assert result.exit_code == 1
            assert "Error: Gist not found: abc123def456" in result.output
    
    def test_update_command_help(self):
        """Test update command help text"""
        runner = CliRunner()
        
        result = runner.invoke(update, ["--help"])
        
        assert result.exit_code == 0
        assert "Update an existing gist" in result.output
        assert "--from-dir" in result.output
        assert "--patterns" in result.output
        assert "--sync" in result.output
        assert "--dry-run" in result.output


class TestDeleteCommand:
    """Test cases for 'gist delete' command"""
    
    def test_delete_command_single_gist_success(self):
        """Test successful deletion of single gist"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.delete_gist.return_value = {
                "success": True,
                "gist_id": "abc123def456",
                "message": "Gist deleted successfully"
            }
            
            # Test force deletion (skip confirmation)
            result = runner.invoke(delete, ["abc123def456", "--force"])
            
            assert result.exit_code == 0
            assert "✅ Gist abc123def456 deleted successfully!" in result.output
            mock_manager.delete_gist.assert_called_once_with("abc123def456")
    
    def test_delete_command_single_gist_with_confirmation(self):
        """Test deletion with user confirmation"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.delete_gist.return_value = {
                "success": True,
                "gist_id": "abc123def456",
                "message": "Gist deleted successfully"
            }
            
            # Simulate user typing 'yes' for confirmation
            result = runner.invoke(delete, ["abc123def456"], input="yes\n")
            
            assert result.exit_code == 0
            assert "⚠️  WARNING: This will permanently delete the gist!" in result.output
            assert "✅ Gist abc123def456 deleted successfully!" in result.output
    
    def test_delete_command_single_gist_cancelled(self):
        """Test deletion cancelled by user"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            
            # Simulate user typing 'no' for confirmation
            result = runner.invoke(delete, ["abc123def456"], input="no\n")
            
            assert result.exit_code == 0
            assert "Deletion cancelled." in result.output
            mock_manager.delete_gist.assert_not_called()
    
    def test_delete_command_batch_success(self):
        """Test successful batch deletion"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.delete_gists_batch.return_value = {
                "success": True,
                "deleted": [
                    {"gist_id": "abc123", "message": "Deleted"},
                    {"gist_id": "def456", "message": "Deleted"}
                ],
                "failed": [],
                "summary": {"total": 2, "deleted": 2, "failed": 0}
            }
            
            result = runner.invoke(delete, ["abc123", "def456", "--force"])
            
            assert result.exit_code == 0
            assert "✅ All 2 gists deleted successfully!" in result.output
            mock_manager.delete_gists_batch.assert_called_once_with(["abc123", "def456"])
    
    def test_delete_command_batch_mixed_results(self):
        """Test batch deletion with mixed success/failure"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.delete_gists_batch.return_value = {
                "success": False,
                "deleted": [{"gist_id": "abc123", "message": "Deleted"}],
                "failed": [{"gist_id": "def456", "error": "Gist not found"}],
                "summary": {"total": 2, "deleted": 1, "failed": 1}
            }
            
            result = runner.invoke(delete, ["abc123", "def456", "--force"])
            
            assert result.exit_code == 0
            assert "⚠️  Batch deletion completed with some errors:" in result.output
            assert "✅ Deleted: 1" in result.output
            assert "❌ Failed: 1" in result.output
            assert "def456: Gist not found" in result.output
    
    def test_delete_command_batch_with_confirmation(self):
        """Test batch deletion with confirmation"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.delete_gists_batch.return_value = {
                "success": True,
                "deleted": [],
                "failed": [],
                "summary": {"total": 2, "deleted": 2, "failed": 0}
            }
            
            # User types "DELETE ALL" for confirmation
            result = runner.invoke(delete, ["abc123", "def456"], input="DELETE ALL\n")
            
            assert result.exit_code == 0
            assert "⚠️  WARNING: This will permanently delete 2 gists!" in result.output
            assert "Type 'DELETE ALL' to confirm" in result.output
    
    def test_delete_command_dry_run_single(self):
        """Test dry run for single gist"""
        runner = CliRunner()
        
        result = runner.invoke(delete, ["abc123def456", "--dry-run"])
        
        assert result.exit_code == 0
        assert "🔍 DRY RUN: Would delete gist abc123def456" in result.output
        assert "To actually delete this gist, run:" in result.output
    
    def test_delete_command_dry_run_batch(self):
        """Test dry run for multiple gists"""
        runner = CliRunner()
        
        result = runner.invoke(delete, ["abc123", "def456", "ghi789", "--dry-run"])
        
        assert result.exit_code == 0
        assert "🔍 DRY RUN: Would delete 3 gists" in result.output
        assert "1. abc123" in result.output
        assert "2. def456" in result.output
        assert "3. ghi789" in result.output
    
    def test_delete_command_from_file(self, tmp_path):
        """Test deletion from file"""
        runner = CliRunner()
        
        # Create temporary file with gist IDs
        gist_file = tmp_path / "gists.txt"
        gist_file.write_text("abc123def456\nxyz789abc012\n")
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.delete_gists_batch.return_value = {
                "success": True,
                "deleted": [],
                "failed": [],
                "summary": {"total": 2, "deleted": 2, "failed": 0}
            }
            
            result = runner.invoke(delete, ["--from-file", str(gist_file), "--force"])
            
            assert result.exit_code == 0
            mock_manager.delete_gists_batch.assert_called_once_with(["abc123def456", "xyz789abc012"])
    
    def test_delete_command_from_file_plus_args(self, tmp_path):
        """Test deletion from file plus command line args"""
        runner = CliRunner()
        
        # Create temporary file with gist IDs
        gist_file = tmp_path / "gists.txt"
        gist_file.write_text("abc123def456\n")
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.delete_gists_batch.return_value = {
                "success": True,
                "deleted": [],
                "failed": [],
                "summary": {"total": 2, "deleted": 2, "failed": 0}
            }
            
            result = runner.invoke(delete, ["xyz789", "--from-file", str(gist_file), "--force"])
            
            assert result.exit_code == 0
            # Should combine both command line args and file contents
            mock_manager.delete_gists_batch.assert_called_once_with(["xyz789", "abc123def456"])
    
    def test_delete_command_json_output(self):
        """Test JSON output format"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.delete_gist.return_value = {
                "success": True,
                "gist_id": "abc123def456",
                "message": "Gist deleted successfully"
            }
            
            result = runner.invoke(delete, ["abc123def456", "--force", "--output", "json"])
            
            assert result.exit_code == 0
            
            # Parse JSON output
            output_data = json.loads(result.output)
            assert output_data["operation"] == "delete"
            assert output_data["success"] is True
            assert output_data["gist_id"] == "abc123def456"
            assert output_data["message"] == "Gist deleted successfully"
    
    def test_delete_command_json_output_batch(self):
        """Test JSON output for batch deletion"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            # Use the single gist delete method since we're passing one gist
            mock_manager.delete_gist.return_value = {
                "success": True,
                "gist_id": "abc123",
                "message": "Gist deleted successfully"
            }
            
            result = runner.invoke(delete, ["abc123", "--force", "--output", "json"])
            
            assert result.exit_code == 0
            
            # Parse JSON output
            output_data = json.loads(result.output)
            assert output_data["operation"] == "delete"
            assert output_data["success"] is True
            assert output_data["gist_id"] == "abc123"
    
    def test_delete_command_quiet_mode(self):
        """Test quiet mode output"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.delete_gist.return_value = {
                "success": True,
                "gist_id": "abc123def456",
                "message": "Gist deleted successfully"
            }
            
            result = runner.invoke(delete, ["abc123def456", "--force", "--quiet"])
            
            assert result.exit_code == 0
            # Should have minimal output in quiet mode
            assert result.output.strip() == ""
    
    def test_delete_command_error_handling(self):
        """Test error handling in delete command"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.delete_gist.side_effect = Exception("Gist not found")
            
            result = runner.invoke(delete, ["abc123def456", "--force"])
            
            assert result.exit_code == 1
            assert "Error: Gist not found" in result.output
    
    def test_delete_command_error_handling_json(self):
        """Test error handling with JSON output"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.delete_gist.side_effect = Exception("Network error")
            
            result = runner.invoke(delete, ["abc123def456", "--force", "--output", "json"])
            
            assert result.exit_code == 1
            
            # Parse JSON error output
            output_data = json.loads(result.output)
            assert output_data["operation"] == "delete"
            assert output_data["success"] is False
            assert "Network error" in output_data["error"]
    
    def test_delete_command_no_gist_ids(self):
        """Test error when no gist IDs provided"""
        runner = CliRunner()
        
        result = runner.invoke(delete, [])
        
        assert result.exit_code == 1  # Our custom error handling
        assert "Error: No gist IDs specified" in result.output
    
    def test_delete_command_help(self):
        """Test delete command help"""
        runner = CliRunner()
        
        result = runner.invoke(delete, ["--help"])
        
        assert result.exit_code == 0
        assert "Delete one or more gists permanently" in result.output
        assert "⚠️  WARNING: This action is irreversible!" in result.output
        assert "--force" in result.output
        assert "--from-file" in result.output
        assert "--dry-run" in result.output
        assert "--quiet" in result.output
        assert "--output" in result.output


class TestListCommand:
    """Test cases for 'gist list' command"""
    
    def test_list_command_basic(self):
        """Test basic list command"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.list_gists.return_value = {
                "gists": [
                    {
                        "id": "aa5a315d61ae9438b18d",
                        "description": "Hello World Examples",
                        "public": True,
                        "files": {"hello_world.rb": {"filename": "hello_world.rb", "language": "Ruby", "size": 167}},
                        "created_at": "2010-04-14T02:15:15Z",
                        "updated_at": "2011-01-26T19:06:43Z"
                    }
                ],
                "total_count": 1,
                "page": 1,
                "per_page": 30,
                "has_more": False
            }
            
            result = runner.invoke(list_command, [])
            
            assert result.exit_code == 0
            assert "aa5a315d61ae9438" in result.output  # Truncated ID
            assert "Hello World Examples" in result.output
            assert mock_manager.list_gists.called
    
    def test_list_command_json_output(self):
        """Test list command with JSON output"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_data = {
                "gists": [
                    {
                        "id": "aa5a315d61ae9438b18d",
                        "description": "Hello World Examples",
                        "public": True
                    }
                ],
                "total_count": 1,
                "page": 1,
                "per_page": 30,
                "has_more": False
            }
            mock_manager.list_gists.return_value = mock_data
            
            result = runner.invoke(list_command, ["--output", "json"])
            
            assert result.exit_code == 0
            
            # Parse and verify JSON output
            output_data = json.loads(result.output)
            assert output_data == mock_data
            assert mock_manager.list_gists.called
    
    def test_list_command_minimal_output(self):
        """Test list command with minimal output"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.list_gists.return_value = {
                "gists": [
                    {
                        "id": "aa5a315d61ae9438b18d",
                        "description": "Hello World Examples",
                        "public": True
                    }
                ],
                "total_count": 1,
                "page": 1,
                "per_page": 30,
                "has_more": False
            }
            
            result = runner.invoke(list_command, ["--output", "minimal"])
            
            assert result.exit_code == 0
            assert "aa5a315d61ae9438b18d  Hello World Examples" in result.output
            assert mock_manager.list_gists.called
    
    def test_list_command_with_filters(self):
        """Test list command with visibility and pagination filters"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.list_gists.return_value = {
                "gists": [],
                "total_count": 0,
                "page": 2,
                "per_page": 10,
                "has_more": False
            }
            
            result = runner.invoke(list_command, ["--public", "--limit", "10", "--page", "2"])
            
            assert result.exit_code == 0
            
            # Verify the correct parameters were passed
            mock_manager.list_gists.assert_called_with(
                visibility="public",
                since=None,
                limit=10,
                page=2
            )
    
    def test_list_command_with_since_filter(self):
        """Test list command with since date filter"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.list_gists.return_value = {
                "gists": [],
                "total_count": 0,
                "page": 1,
                "per_page": 30,
                "has_more": False
            }
            
            result = runner.invoke(list_command, ["--since", "2024-01-01"])
            
            assert result.exit_code == 0
            
            # Verify the correct parameters were passed
            mock_manager.list_gists.assert_called_with(
                visibility=None,
                since="2024-01-01",
                limit=30,
                page=1
            )
    
    def test_list_command_error_handling(self):
        """Test list command error handling"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.list_gists.side_effect = Exception("Authentication error")
            
            result = runner.invoke(list_command, [])
            
            assert result.exit_code == 1
            assert "Error: Authentication error" in result.output
    
    def test_list_command_error_json_output(self):
        """Test list command error handling with JSON output"""
        runner = CliRunner()
        
        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.list_gists.side_effect = Exception("Network error")
            
            result = runner.invoke(list_command, ["--output", "json"])
            
            assert result.exit_code == 1
            
            # Parse JSON error output
            output_data = json.loads(result.output)
            assert output_data["operation"] == "list"
            assert output_data["success"] is False
            assert "Network error" in output_data["error"]
    def test_list_command_registered_as_list(self):
        """Test the command is exposed as 'gist list' without shadowing builtin list()"""
        import gist_manager.cli as cli_module

        assert main.commands["list"] is list_command
        assert "list" not in vars(cli_module)

        runner = CliRunner()

        with patch("gist_manager.cli.GistManager") as mock_manager_class:
            mock_manager = mock_manager_class.return_value
            mock_manager.delete_gist.return_value = {
                "success": True,
                "gist_id": "abc123def456",
                "message": "Gist deleted successfully"
            }

            # delete calls list(gist_ids); this must be the builtin, not the CLI command
            result = runner.invoke(main, ["delete", "abc123def456", "--force"])

            assert result.exit_code == 0
            mock_manager.delete_gist.assert_called_once_with("abc123def456")
